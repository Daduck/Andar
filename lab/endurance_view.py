"""Compact E6 evidence. Every ratio stays within a single local paired series."""

from collections import defaultdict

from . import endurance as plan, evidence as e, paired

METRICS = tuple(paired.measures({"version": 4}))
PASS = ("control guardrails met", "mixed target met")


def compact(view, *, study=plan):
    cfg = study.definitions()[view["alias"]]
    e.require(view["state"] == "finished" and view["total"] == len(view["attempts"]))
    costs = defaultdict(float)
    groups = defaultdict(list)
    for a in view["attempts"]:
        e.require(a["state"] == "accepted")
        if a["stage"] != "comparison":
            costs["diagnostic" if a["depth"] == 4 else a["panel"].split("-")[0]] += a["seconds"]
            continue
        key = a["panel"], a["depth"], a["candidate"], a["reference"]
        groups[key].append(a)
    results = []
    for (panel, depth, candidate, reference), series in groups.items():
        e.require([a["first"] for a in series] == [False, True, False, True, False])
        last = series[-1]
        metrics = {s["metric"]: {k: s[k] for k in ("median", "low", "high", "tolerance", "outcome")}
                   for s in last["scores"] if s["metric"] in METRICS}
        e.require(set(metrics) == set(METRICS))
        results.append(dict(panel=panel, depth=depth, candidate=candidate, reference=reference,
                            decision=last["decision"], metrics=metrics))
    return dict(name=view["alias"], machine=view["machine"], purpose=cfg["purpose"],
                workload=cfg["workload"], seconds=view["seconds"], controls=dict(costs),
                pairs=view["total"], results=results)


def calibration(campaigns):
    changes = []
    for c in campaigns:
        if c["purpose"] != "primary" or c["workload"] not in ("mixed", "repeat"):
            continue
        rows = c["results"]
        for d in (1, 16):
            for i, name in enumerate(plan.FINALISTS):
                def pick(panel):
                    return next(r for r in rows if r["depth"] == d and r["candidate"] == name
                                and r["panel"] == panel)
                common, full = pick("common"), pick(f"dedicated-{i}")
                changes.append(dict(name=c["name"], candidate=name, depth=d,
                    reference=common["reference"] != full["reference"],
                    verdict=common["decision"] != full["decision"],
                    outcomes=[m for m in METRICS if common["metrics"][m]["outcome"] !=
                              full["metrics"][m]["outcome"]]))
    return changes


def coverage(campaigns):
    """Count distinct frozen workloads/inputs. Replaying a block adds no coverage."""
    seen, curve = set(), []
    for c in campaigns:
        cfg = plan.definitions()[c["name"]]
        key = cfg["workload"], cfg["seeds"][0]
        repeat = key in seen
        seen.add(key)
        curve.append(dict(name=c["name"], unique=len(seen), repeat=repeat))
    return curve


def gaps(db, alias, start, end):
    prev, longest, polls = start, 0, 0
    for at, state in db.execute(
            "SELECT at,state FROM contacts WHERE alias=? AND at BETWEEN ? AND ? ORDER BY rowid",
            (alias, start, end)):
        e.require(at >= prev, "contact clock")
        if state in ("idle", "active", "accepted", "incompatible", "duplicate"):
            longest = max(longest, at-prev)
            prev = at
            polls += 1
    return dict(contacts=polls, gap=max(longest, end-prev))


def availability(db, opts, workers):
    start = opts.get("started")
    if start is None:
        return dict(start=None, end=None, elapsed=0, contacts=[])
    observed = db.execute("SELECT max(at) FROM contacts").fetchone()[0] or start
    end = min(start+plan.WINDOW, opts.get("finished", max(start, observed)))
    return dict(start=start, end=opts.get("finished"), elapsed=end-start,
                contacts=[dict(machine=machine, **gaps(db, alias, start, end))
                          for alias, machine in workers.items()])


def project(db, campaigns, pool, opts):
    labels = {row[0]: w["machine"] for row, w in zip(
        db.execute("SELECT alias FROM workers ORDER BY rowid"), pool["workers"], strict=True)}
    return dict(window=availability(db, opts, labels), campaigns=campaigns,
                curve=coverage(campaigns), changes=calibration(campaigns))
