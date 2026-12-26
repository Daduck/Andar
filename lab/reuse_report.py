"""Reconstruct local development curves without exporting jobs or reserved inputs."""

from collections import Counter, defaultdict
from . import evidence as e, public, reuse_plan as reuse
from .search_report import BYTES, RATE, TAIL

COLUMNS = ("slots", "cache_bytes", "history_bytes", "range_pages", "reference_slots",
           "source_bytes", "a_hits", "b_hits", "a_misses", "b_misses", "a_admissions",
           "scan_admissions", "a_bypass", "b_bypass", "evictions", "history_returns", "rereads")


def rank(row):
    return row["losses"], -row["worst"], -row["mean"], reuse.SPACE.index(row["candidate"])


def series(rows, limit, count):
    eligible = [r for r in rows if r["elapsed"] <= limit and r["round"] <= count]
    if not eligible:
        return None
    r = min(eligible, key=rank)
    return dict(candidate=r["candidate"], losses=r["losses"], worst=r["worst"],
                mean=r["mean"], count=len(eligible))


def curves(history):
    for run in range(1, len(reuse.SEEDS)+1):
        for stage in ("quick", "extend"):
            groups = [[r for r in history if (r["run"], r["stage"], r["arm"]) == (run, stage, a)]
                      for a in reuse.ARMS]
            count = min(map(len, groups))
            limit = min((g[-1]["elapsed"] if g else 0) for g in groups)
            for arm, group in zip(reuse.ARMS, groups):
                if not group:
                    continue
                best = min(group, key=rank)
                latest = group[-1]
                seconds = latest["elapsed"]
                first = next((r["elapsed"] for r in group if r["target"] and not r["losses"]), None)
                yield dict(arm=arm, run=run, stage=stage, seconds=seconds, count=len(group),
                           planner=latest["planner"], first=first, candidate=best["candidate"],
                           losses=best["losses"], worst=best["worst"], mean=best["mean"],
                           latest=latest["worst"], stale=len(group)-best["round"],
                           coverage=len(set(r["candidate"] for r in group)), matched=count, limit=limit,
                           byTime=series(group, limit, len(group)), byCount=series(group, seconds, count),
                           gainPerHour=(group[0]["losses"] - best["losses"])*3600/seconds if seconds else None)


def selection(j):
    matrices, observations, controls, selected = {}, {}, defaultdict(dict), {}
    elapsed, planning = Counter(), Counter()
    seen, costs, history = set(), Counter(), []
    timeline = {}
    for attempt, job, seconds, state in j.charges:
        if "arm" not in job:
            costs["controls" if job["stage"] == "full" else "files"] += seconds
            continue
        key = job["arm"], job["search_seed"]
        elapsed[key] += seconds
        planning[key] += public.number(j.overhead[attempt])
        timeline[attempt] = elapsed[key], planning[key]

    for attempt, (job, rows, seconds, utc) in zip(j.accepted_ids, j.results, strict=True):
        stage = job["stage"]
        if stage == "snapshot" and "selected" in job:
            selected = job["selected"]
        if stage not in reuse.CELLS:
            continue
        run = reuse.SEEDS.index((job["search_seed"], job["seed"])) + 1
        name = job["candidate"]
        matrix = matrices.setdefault(f"{run}/{name}", {})
        for k, row in rows.items():
            entry = [row[field] for field in COLUMNS]
            e.require(matrix.setdefault(k, entry) == entry, "replay")
        if stage == "full":
            controls[run][name] = rows
            continue
        arm = job["arm"]
        key = run, arm, name
        current = observations.setdefault(key, {})
        current.update(rows)
        (losses, worst, avg), cells = reuse.evaluate(current, controls[run])
        mixed = next(c["delta"] for c in cells if c["key"] == "mixed/32768")
        cumulative, overhead = timeline[attempt]
        history.append(dict(arm=arm, stage=stage, run=run, candidate=name, round=job["round"],
                            parent=job["parent"], why=job["why"], parameters=job["parameters"],
                            repeated=(run, name, stage) in seen, seconds=seconds, utc=utc,
                            elapsed=cumulative, planner=overhead, losses=losses, worst=-worst,
                            mean=-avg, mixed=mixed, target=mixed >= 20))
        seen.add((run, name, stage))
    return history, list(curves(history)), dict(matrices=matrices, columns=COLUMNS, selected=selected,
                                                costs=dict(costs), space=len(reuse.SPACE))


def verdicts(rows, complete):
    groups = defaultdict(list)
    for r in rows:
        if r["stage"] == "comparison" and r["depth"] != 4 and r["candidate"] in reuse.SPACE:
            groups[r["candidate"]].append(r)
    total = 2 * (len(reuse.WORKLOADS) + len(reuse.HOLDOUT))
    for name, group in groups.items():
        fresh = sum(r["workload"].startswith("reserved") for r in group)
        decisions = [r["decision"] for r in group]
        verdict = "pending"
        if complete:
            if len(group) < total or fresh != 2 * len(reuse.HOLDOUT) or "incomplete" in decisions:
                verdict = "partial panel"
            elif all(d == "cell passed" for d in decisions):
                verdict = "eligible for review"
            elif all(d in ("cell passed", "inconclusive") for d in decisions):
                verdict = "inconclusive"
            else:
                verdict = "rejected"
        yield dict(candidate=name, decision=verdict, checked=fresh, total=total,
                   reserved=2*len(reuse.HOLDOUT), passed=decisions.count("cell passed"),
                   uncertain=sum(any(r["metrics"][m]["outcome"] == "inconclusive"
                                     for m in (BYTES, RATE, TAIL)) for r in group))
