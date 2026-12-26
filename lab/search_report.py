"""Recompute paired estimates and decisions from the local search journal."""

from collections import defaultdict
from statistics import median
from . import evidence as e, paired, public, search_plan as plan

BYTES, RATE, TAIL = "file_bytes", "A_requests_per_second", "A_p99_ns"
COSTS = (BYTES, RATE, TAIL, "cpu_seconds", "peak_rss_bytes")
METRICS = (*COSTS, "B_requests", "B_p99_ns", "scan_seconds", "requests_per_second")


def label(job):
    if job["seed"] == 42:
        return job["workload"]
    if job.get("research"):
        from .reuse_plan import HOLDOUT
        return f'reserved {HOLDOUT.index((job["seed"], job["workload"])) + 1}'
    return f'reserved {plan.HOLDOUT.index((job["seed"], job["workload"])) + 1}'


def verify_pair(job, pair):
    e.require(set(pair) == {"reference", "candidate"})
    for role, row in pair.items():
        name = job[role]
        probe = job["stage"] == "overhead" and role == "candidate"
        paired.verify_row(row, job, name, job["allocation"][name], probe, e.digest([job, role]))
        e.require((row["scan_seconds"] or 0) <= 10, "scan-limit")
        if probe:
            public.diagnosis(row["diagnosis"])


def estimate(pairs, noise, name, depth):
    left, right = zip(*(plan.metric(p, name) for p in pairs))
    stats = paired.statistics(plan.deltas(pairs, name), plan.deltas(noise, name),
                              exact=name == BYTES and depth == 1)

    def center(values):
        return None if None in values else median(values)

    return dict(stats, reference=center(left), value=center(right))


def decision(job, metrics):
    if job["stage"] != "comparison" or job["depth"] == 4 or job["candidate"] == "direct":
        return "diagnostic"
    if min(metrics[m]["count"] for m in (BYTES, RATE, TAIL)) < 5:
        return "incomplete"
    if job.get("planned", 0) > metrics[BYTES]["count"]:
        return "incomplete"
    mixed = job["workload"] == "mixed"
    engine = job["candidate"] == plan.ENGINE
    if metrics[BYTES]["median"] < -5:
        return "byte regression"
    if mixed and not engine and metrics[BYTES]["median"] < 20:
        return "byte target missed"
    if min(metrics[k]["median"] for k in (RATE, TAIL)) < -5:
        return "A guardrail missed"
    if any(metrics[k]["outcome"] == "inconclusive" for k in (BYTES, RATE, TAIL)):
        return "inconclusive"
    if mixed and engine and job["depth"] == 16:
        if any(metrics[m]["median"] < target or metrics[m]["outcome"] != "improved"
               for m, target in [(RATE, 10), (TAIL, 5)]):
            return "engine target missed"
    return "cell passed"


def frontier(rows):
    # Compare absolute medians only within the same schedule, depth and reference.
    groups = defaultdict(list)
    for row in rows:
        if row["stage"] != "comparison" or row["count"] < (row.get("planned") or 5):
            continue
        vector = [row["metrics"][m]["value"] for m in COSTS]
        if None not in vector:
            vector[1] *= -1
            groups[row["workload"], row["depth"], row["reference"]].append((vector, row))
    for group in groups.values():
        for v, row in group:
            if len(group) <= 1:
                continue
            row["frontier"] = not any(
                other != v and all(x <= y for x, y in zip(other, v)) for other, _ in group)


def comparisons(results):
    noise = defaultdict(list)
    groups = {}
    for job, result, seconds, utc in results:
        stage = job["stage"]
        if stage not in ("calibration", "noise", "comparison", "overhead"):
            continue
        verify_pair(job, result)
        key = (label(job), job["depth"], job["reference"])
        if stage == "noise":
            noise[key].append(result)
        group = groups.setdefault((*key, stage, job["candidate"]), [])
        group.append((result, seconds, utc, job))
    rows = []
    for (w, depth, ref, stage, candidate), group in groups.items():
        pairs, seconds, times, jobs = zip(*group)
        baseline = noise[w, depth, ref] if stage != "calibration" else []
        metrics = {m: estimate(pairs, baseline, m, depth) for m in METRICS}
        row = dict(stage=stage, candidate=candidate, reference=ref, workload=w,
                   depth=depth, count=len(group), seconds=sum(seconds), utc=times[-1],
                   metrics=metrics, decision=decision(jobs[-1], metrics))
        if jobs[0].get("research"):
            row.update(epochs=jobs[0]["epochs"], planned=jobs[0].get("planned"))
            row["traffic"] = {
                role: {k: {m: median(p[role][k][m] for p in pairs) / row["epochs"]
                           for m in ("cache_hits", "file_reads", "shared")}
                       for k in ("A", "B")} for role in ("reference", "candidate")}
            row["cache"] = jobs[0]["allocation"][candidate]
            row["slowest"] = max(m["scan_seconds"] or 0 for p in pairs for m in p.values())
        if stage == "comparison":
            # Pair history is local and synthetic. Never include a raw job or its input identifiers.
            row["history"] = [dict(utc=t, seconds=s,
                                   changes=[plan.deltas([p], m)[0] for m in METRICS])
                              for t, s, p in zip(times, seconds, pairs)]
            row["measures"] = METRICS
        if stage == "overhead":
            diag = [p["candidate"]["diagnosis"] for p in pairs]
            row["probe"] = {m: median(d[m] for d in diag)
                            for m in ("wait_ns", "held_ns", "page_copies", "wakes", "sleep_ns")}
        rows.append(row)
    frontier(rows)
    return rows


def verdicts(rows, complete):
    groups = defaultdict(list)
    for r in rows:
        if r["stage"] == "comparison" and r["depth"] != 4 and r["candidate"] != "direct":
            groups[r["candidate"]].append(r)
    for name, group in groups.items():
        confirmed = [r for r in group if r["workload"].startswith("reserved")]
        decisions = [r["decision"] for r in group]
        verdict = "pending"
        if complete and len(group) == 28 and len(confirmed) == 4:
            if all(d == "cell passed" for d in decisions):
                verdict = "eligible for review"
            elif any(d not in ("inconclusive", "incomplete", "cell passed") for d in decisions):
                verdict = "rejected"
            else:
                verdict = "inconclusive"
        yield dict(candidate=name, decision=verdict, checked=len(confirmed),
                   uncertain=sum(any(r["metrics"][k]["outcome"] == "inconclusive"
                                     for k in (BYTES, RATE, TAIL)) for r in group),
                   passed=decisions.count("cell passed"))
