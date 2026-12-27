"""Offline E6 qualification from immutable task definitions and accepted receipts."""
import argparse
from contextlib import closing
import ipaddress
import json
from pathlib import Path
import sqlite3
from statistics import median, quantiles
import tempfile

from . import endurance as plan, endurance_view as view, evidence as e
from . import fleet, history as h, public, receipt, sustained


def matched(results):
    changes, spans = [], {}
    previous = 0
    for block in plan.blocks():
        names = [c["campaign"] for _, c in block]
        mode, i, _ = names[0].split("-")
        left, right = [results[name] for name in names]
        begin = min(left[0], right[0])
        end = max(left[1], right[1])
        overlap = min(left[1], right[1]) - max(left[0], right[0])
        e.require(previous <= begin and (overlap > 0) == (mode == "dual"), "block overlap")
        previous = end
        spans[mode, i] = end-begin
    for i in range(5):
        changes.append(100*(spans["solo", str(i)] / spans["dual", str(i)]-1))
    return previous, dict(blocks=changes, median=median(changes),
                          quartiles=quantiles(changes, method="inclusive")[::2],
                          elapsed={m: sum(v for (k, _), v in spans.items() if k == m)
                                   for m in ("solo", "dual")})


def replay(db, isolated, task, row, identity, log, *, study=plan):
    name = row["name"]
    spec = json.loads(task["spec"])
    cfg = study.definitions()[name]
    local = h.History(db, name)
    e.require(local.config == spec["config"] == cfg and local.plan["identity"] == identity)
    e.require(local.jobs == spec["jobs"] == list(plan.jobs(cfg, local.jobs[0]["inputs"])))
    e.require(local.control == "finished" and len(local.events) == 2*len(local.jobs)+2)
    proof = receipt.pack(local, local.events[-1]["payload"]["size"])
    e.require(e.digest(proof) == row["receipt"] == log[name, "accepted"]["digest"], "receipt digest")
    with h.transaction(isolated):
        verified = receipt.evaluate(isolated, spec, identity, proof)
    e.require(json.loads(row["cost"]) == dict(seconds=verified.seconds, cpu_seconds=verified.cpu,
                                              trials=verified.trials, disk_mib=64))
    for state in ("active", "accepted"):
        event = log[name, state]
        e.require(event["gen"] == 1 and event["alias"] == row["alias"])
    start = row["started"]
    end = log[name, "accepted"]["at"]
    e.require(start <= log[name, "active"]["at"] < end)
    return (start, end), view.compact(public.project(local, row["alias"]), study=study)


def analysis(campaigns, spans, start, end):
    """Report worker occupancy separately from useful comparison time."""
    window = [c for c in campaigns if c["purpose"] not in ("solo", "dual")]
    e.require(end > start and any(c["purpose"] == "probe" for c in window), "no exploration")
    elapsed = end-start
    unique = view.coverage(window)[-1]["unique"]
    utilization = {}
    for alias in plan.HOSTS:
        work = [c for c in window if c["machine"] == alias]
        durations = [spans[c["name"]] for c in work]
        durations.sort()
        cursor = start
        longest = 0
        for a, b in durations:
            longest = max(longest, min(a, start+plan.WINDOW)-cursor)
            cursor = b
        longest = max(longest, start+plan.WINDOW-cursor)
        busy = sum(b-a for a, b in durations)
        seconds = sum(c["seconds"] for c in work)
        controls = sum(sum(c["controls"].values()) for c in work)
        e.require(busy <= elapsed+.001 and controls <= seconds and seconds <= busy+.001)
        utilization[alias] = dict(lease_seconds=busy, idle=elapsed-busy, seconds=seconds,
                                  longest_window_idle=longest,
                                  controls=controls, comparisons=seconds-controls,
                                  probes=sum(c["purpose"] == "probe" for c in work),
                                  confirmations=sum(c["purpose"] == "confirmation" for c in work))
    # A finite queue followed by hours of idle polling is not a sustained study.
    cursor = start
    for a, b in sorted(spans[c["name"]] for c in window):
        e.require(min(a, start+plan.WINDOW)-cursor <= 120, "empty queue")
        cursor = max(cursor, b)
    e.require(start+plan.WINDOW-cursor <= 120, "empty queue")
    checks = view.calibration(window)
    e.require(len(checks) == 24, "missing matched controls")
    changes = [r for r in checks if r["reference"] or r["verdict"] or r["outcomes"]]
    panels = [c for c in window if c["purpose"] == "primary" and c["workload"] in ("mixed", "repeat")]
    calibration = {}
    for alias in plan.HOSTS:
        totals = {k: sum(c["controls"][k] for c in panels if c["machine"] == alias)
                  for k in ("common", "dedicated")}
        calibration[alias] = dict(**totals, saving=totals["dedicated"]-totals["common"])
    decisions = {}
    for candidate in plan.FINALISTS:
        # Keep all independent controls and common comparisons. Reject
        # qualification on missing primary cells or unresolved A effects.
        cells = [(c["name"], r) for c in window if c["purpose"] != "probe"
                 for r in c["results"] if r["depth"] != 4 and r["candidate"] == candidate]
        expected = sum(candidate in choices for _, cfg in plan.schedule()
                       if cfg["purpose"] in ("primary", "confirmation")
                       for d in (1, 16) for _, choices in plan.panels(cfg, d))
        e.require(len(cells) == expected, "missing evidence")
        blocked = [[n, r["depth"], r["panel"], r["decision"]] for n, r in cells
                   if r["decision"] not in view.PASS]
        ambiguous = any(r["candidate"] == candidate for r in changes)
        decisions[candidate] = dict(cells=len(cells), blocked=blocked,
                                    calibration_conflict=ambiguous,
                                    qualified=not blocked and not ambiguous)
    return dict(unique=unique, repeats=len(window)-unique, hours=elapsed/3600,
                per_hour=unique*3600/elapsed, workers=utilization, controls=calibration,
                changes=len(changes), candidates=decisions)


def qualify(db, isolated):
    opts = fleet.settings(db)
    e.require(not ipaddress.ip_address(opts["host"]).is_loopback, "loopback")
    e.require(opts["group_budget"] == plan.GROUP_LIMITS and opts["ttl"] == 120 and
              opts["budget"] == {k: v*2 for k, v in plan.GROUP_LIMITS.items()})
    e.require("started" in opts and opts.get("finished", 0) >= opts["started"]+plan.WINDOW,
              "window incomplete")
    sustained.check_workers(db)
    workers = {r["alias"]: r for r in db.execute("SELECT * FROM workers")}
    e.require(set(workers) == set(plan.HOSTS))
    window = view.availability(db, opts, {k: k for k in plan.HOSTS})
    for contact in window["contacts"]:
        e.require(contact["contacts"] and contact["gap"] <= opts["ttl"], "availability gap")
    for alias, worker in workers.items():
        identity = json.loads(worker["info"])["identity"]
        e.require(receipt.revision(identity) == opts["revision"])
        e.require(identity["build"]["os"] == ("windows" if alias == "north" else "macos"))
        e.require(min(fleet.remaining(db, worker["physical"]).values()) >= 0)
    expected = {cfg["campaign"]: target for target, cfg in plan.schedule()}
    tasks = {r["name"]: r for r in db.execute("SELECT * FROM tasks")}
    e.require(expected.keys() == tasks.keys())
    for name, t in tasks.items():
        spec = json.loads(t["spec"])
        e.require(t["target"] == expected[name] and spec["config"] == plan.definitions()[name]
                  and spec["revision"] == opts["revision"] and t["retries"] == 0)
        e.require(t["state"] == "accepted" or
                  (name.startswith("probe-") and t["state"] in ("held", "paused")), "unfinished")
    accepted = {n for n, t in tasks.items() if t["state"] == "accepted"}
    events = list(db.execute("SELECT * FROM ledger WHERE state IN ('active','accepted','queued')"))
    log = {(r["name"], r["state"]): r for r in events}
    e.require(len(events) == len(log) and
              all({k for k, s in log if s == state} == accepted for state in ("active", "accepted")))
    e.require({r[0] for r in db.execute("SELECT DISTINCT campaign FROM events")} == accepted)
    results, campaigns, free = {}, [], dict.fromkeys(workers, 0)
    for row in db.execute("SELECT * FROM leases ORDER BY started"):
        name, alias = row["name"], row["alias"]
        e.require(row["gen"] == 1 and row["state"] == "accepted" and expected[name] in (None, alias))
        e.require(workers[alias]["physical"] == row["physical"])
        identity = json.loads(workers[alias]["info"])["identity"]
        span, data = replay(db, isolated, tasks[name], row, identity, log)
        e.require(free[alias] <= span[0] and log[name, "queued"]["at"] <= span[0])
        results[name], free[alias] = span, span[1]
        campaigns.append(data)
    e.require(results.keys() == accepted)
    last, speed = matched(results)
    start, end = opts["started"], opts["finished"]
    e.require(last <= start and max(free.values()) <= end)
    barrier = max(b for n, (_, b) in results.items() if n.startswith("primary-"))
    for n, (a, b) in results.items():
        if n.startswith(("primary-", "confirmation-", "probe-")):
            e.require(log[n, "queued"]["at"] >= (barrier if n.startswith("confirmation-") else start))
            e.require(not n.startswith("probe-") or a < start+plan.WINDOW)
    campaigns.sort(key=lambda c: results[c["name"]][1])
    curve = view.coverage(campaigns)
    return dict(window=window, matched=speed, spans=results, campaigns=campaigns,
                analysis=analysis(campaigns, results, start, end),
                curve=curve, changes=view.calibration(campaigns))


def audit(root):
    with h.review_copy(root) as snapshot, tempfile.TemporaryDirectory() as tmp, \
            closing(h.connect(Path(tmp))) as isolated, \
            closing(sqlite3.connect(snapshot / "history.sqlite")) as db:
        db.row_factory = sqlite3.Row
        return qualify(db, isolated)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    result = audit(args.root)
    print(e.encode(dict(window=result["window"], matched=result["matched"],
                        accepted=len(result["campaigns"]), unique=result["curve"][-1]["unique"])))
    print(e.encode(result["analysis"]))
    print("Journal checks passed. Physical separation requires operator confirmation.")
