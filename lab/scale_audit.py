"""Offline E7 audit. Exclude recovery, incomplete controls and post-cutoff drains."""
import argparse
from contextlib import closing
import ipaddress
import json
from pathlib import Path
import sqlite3
from statistics import median, quantiles
import tempfile

from . import endurance_audit, endurance_view, evidence as e, fleet, history as h
from . import pilot, receipt, scale, scale_plan as plan


def matched(spans, previous):
    elapsed = {}
    for block in plan.blocks():
        names = [c["campaign"] for _, c in block]
        intervals = [spans[n] for n in names]
        begin, end = min(a for a, _ in intervals), max(b for _, b in intervals)
        size = len(dict(block))
        overlap = max(sum(a <= t < b for a, b in intervals) for t, _ in intervals)
        e.require(begin >= previous and overlap == size, "matched overlap")
        previous = end
        elapsed[names[0].split("-")[1], size] = end-begin
    totals = [sum(v for (_, k), v in elapsed.items() if k == size) for size in (1, 2, 3)]
    deltas = []
    for left, right in ((1, 2), (2, 3), (1, 3)):
        changes = [100*(elapsed[f"b{i}", left] / elapsed[f"b{i}", right]-1) for i in range(6)]
        deltas.append(dict(before=left, after=right, blocks=changes, median=median(changes),
                           quartiles=quantiles(changes, method="inclusive")[::2],
                           aggregate=100*(totals[left-1]/totals[right-1]-1)))
    return previous, dict(seconds=totals, deltas=deltas)


def idle(intervals, start, stop):
    cursor, longest, busy = start, 0, 0
    for a, b in sorted(intervals):
        longest = max(longest, a-cursor)
        busy += max(0, min(stop, b)-max(cursor, a))
        cursor = max(cursor, b)
    return dict(longest=max(longest, stop-cursor), busy=busy)


def window(db, w, spans, campaigns):
    size, start, end = w["size"], w["start"], w["drained"]
    cutoff = start + plan.WINDOW
    names = [c["campaign"] for c in plan.stream(size) if c["campaign"] in spans]
    e.require(end >= cutoff and names == [f"scale-w{size}-{i}" for i in range(len(names))], "prefix")
    e.require(all(start <= spans[n][0] < cutoff and spans[n][1] <= end for n in names))
    e.require(idle([spans[n] for n in names], start, cutoff)["longest"] <= 120, "empty window")
    completed = [n for n in names if spans[n][1] <= cutoff]
    prefix = next((i for i, n in enumerate(names) if spans[n][1] > cutoff), len(names))
    workers = {}
    for alias in plan.HOSTS[:size]:
        contact = endurance_view.gaps(db, alias, start, cutoff)
        work = [n for n in names if campaigns[n]["machine"] == alias]
        e.require(work and contact["contacts"] and contact["gap"] <= 120, "worker availability")
        occupancy = idle([spans[n] for n in work], start, cutoff)
        workers[alias] = dict(**contact, **occupancy, idle=plan.WINDOW-occupancy["busy"],
                              completed=sum(n in completed for n in work),
                              seconds_with_drain=sum(campaigns[n]["seconds"] for n in work),
                              controls_with_drain=sum(sum(campaigns[n]["controls"].values()) for n in work))
    e.require(sum(v["completed"] for v in workers.values()) == len(completed))
    overhead = dict(db.execute("""SELECT operation,sum(seconds) FROM overhead
                                  WHERE at BETWEEN ? AND ? GROUP BY operation""", (start, cutoff)))
    return dict(size=size, completed=len(completed), prefix=prefix, drain=len(names)-len(completed),
                drain_seconds=end-cutoff, workers=workers, overhead=overhead,
                per_hour=len(completed)*3600/plan.WINDOW, pairs_per_hour=len(completed)*56*3600/plan.WINDOW)


def qualify(db, isolated, original):
    opts = fleet.settings(db)
    e.require(not ipaddress.ip_address(opts["host"]).is_loopback and opts.get("finished"))
    scale.check_workers(db)
    scale.check_plan(db)
    scale.check_recovery(db)
    pilot.original_receipt(db, original, plan.RECOVERY)
    workers = {r["alias"]: r for r in db.execute("SELECT * FROM workers")}
    for alias, worker in workers.items():
        build = json.loads(worker["info"])["identity"]["build"]
        e.require(build["os"] == ("macos" if alias == "south" else "windows"))
        e.require(min(fleet.remaining(db, worker["physical"]).values()) >= 0)
    tasks = {r["name"]: r for r in db.execute("SELECT * FROM tasks")}
    accepted = {n for n, t in tasks.items() if t["state"] == "accepted"}
    for n, task in tasks.items():
        e.require(json.loads(task["spec"])["revision"] == opts["revision"])
        e.require(n in accepted or (n.startswith("scale-w") and task["state"] in ("paused", "held")))
    e.require(accepted == {r[0] for r in db.execute("SELECT DISTINCT campaign FROM events")})
    events = list(db.execute("""SELECT * FROM ledger WHERE state IN ('active','accepted','queued')
                              AND name != ?""", (plan.RECOVERY,)))
    log = {(r["name"], r["state"]): r for r in events}
    e.require(len(events) == len(log) and all({k for k, s in log if s == state}
              == accepted-{plan.RECOVERY} for state in ("active", "accepted")))
    spans, campaigns, free = {}, {}, dict.fromkeys(workers, 0)
    for row in db.execute("SELECT * FROM leases ORDER BY started"):
        n, alias = row["name"], row["alias"]
        e.require(workers[alias]["physical"] == row["physical"])
        identity = json.loads(workers[alias]["info"])["identity"]
        if n == plan.RECOVERY:
            if row["gen"] == 1:
                limits = plan.definitions()[n]["limits"]
                e.require(json.loads(row["cost"]) == {k: limits[k] for k in fleet.UNITS})
            else:
                e.require(row["gen"] == 2 and row["state"] == "accepted")
                local = h.History(db, n)
                proof = receipt.pack(local, local.events[-1]["payload"]["size"])
                e.require(e.digest(proof) == row["receipt"])
                receipt.evaluate(isolated, json.loads(tasks[n]["spec"]), identity, proof)
            continue
        e.require(row["gen"] == 1 and row["state"] == "accepted" and tasks[n]["target"] in (None, alias))
        if n.startswith("scale-w"):
            e.require(alias in plan.HOSTS[:int(n.split("-")[1][1])])
        span, data = endurance_audit.replay(db, isolated, tasks[n], row, identity, log, study=plan)
        e.require(free[alias] <= span[0] and log[n, "queued"]["at"] <= span[0])
        spans[n], free[alias], campaigns[n] = span, span[1], data
    e.require(spans.keys() == accepted-{plan.RECOVERY})
    late = db.execute("SELECT min(at) FROM ledger WHERE name=? AND state='late'", (plan.RECOVERY,)).fetchone()[0]
    last, speed = matched(spans, late)
    e.require(tuple(w["size"] for w in opts["windows"]) == plan.ORDER)
    windows = []
    for w in opts["windows"]:
        e.require(last <= w["start"])
        windows.append(window(db, w, spans, campaigns))
        last = w["drained"]
    e.require(last == opts["finished"])
    common = min(w["prefix"] for w in windows)
    e.require(common > 0)
    for w, summary in zip(opts["windows"], windows):
        summary["common_seconds"] = max(spans[f"scale-w{w['size']}-{i}"][1]
                                        for i in range(common))-w["start"]
    return dict(matched=speed, windows=windows, common=common, accepted=len(campaigns),
                unique=len({plan.definitions()[n]["seeds"][0] for n in campaigns}))


def audit(root, original):
    with h.review_copy(root) as snapshot, tempfile.TemporaryDirectory() as tmp, \
            closing(h.connect(Path(tmp))) as isolated, \
            closing(sqlite3.connect(snapshot / "history.sqlite")) as db:
        db.row_factory = sqlite3.Row
        return qualify(db, isolated, original)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--original", required=True, type=Path)
    args = cli.parse_args()
    print(e.encode(audit(args.root, args.original)))
    print("Journal checks passed. Physical separation requires operator confirmation.")
