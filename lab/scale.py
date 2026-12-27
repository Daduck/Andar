"""Operate the three-host experiment with the private pool protocol."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import time

from . import agent, evidence as e, fleet, history as h, pilot, receipt, scale_plan as plan, slot, sustained


def check_workers(db, now=None):
    rows = db.execute("SELECT * FROM workers").fetchall()
    e.require({r["alias"] for r in rows} == set(plan.HOSTS))
    hosts, groups = set(), set()
    for row in rows:
        alias = row["alias"]
        e.require(row["info"] and not row["revoked"], "enroll all workers")
        info = json.loads(row["info"])
        identity, caps = info["identity"], info["caps"]
        configs = plan.allowed(alias)
        e.require(receipt.revision(identity) == fleet.settings(db)["revision"])
        e.require(sorted(caps["allowed"]) == sorted(map(e.digest, configs)) and
                  all(fleet.fits(cfg, caps) for cfg in configs), "allowlist")
        if now is not None:
            e.require(row["seen"] and 0 <= now-row["seen"] < 60 and
                      row["activity"] in ("idle", "active", "accepted", "incompatible", "late"),
                      "wait for all workers to poll")
        hosts.add(identity["host"])
        groups.add(row["physical"])
    e.require(len(groups) == len(hosts) == len(plan.HOSTS), "distinct physical groups required")


def check_plan(db):
    opts = fleet.settings(db)
    e.require(opts.get("scale") and opts["group_budget"] == plan.GROUP_LIMITS and
              opts["budget"] == {k: v*len(plan.HOSTS) for k, v in plan.GROUP_LIMITS.items()}
              and opts["ttl"] == 120)
    expected = {cfg["campaign"]: (host, cfg) for host, cfg in plan.schedule()}
    for name, target, spec, retries in db.execute("SELECT name,target,spec,retries FROM tasks"):
        e.require(expected.pop(name, None) == (target, json.loads(spec)["config"])
                  and retries == int(name == plan.RECOVERY), "schedule")
    e.require(not expected, "missing work")


def check_recovery(db):
    name = plan.RECOVERY
    row = db.execute("SELECT * FROM leases WHERE name=? AND state='accepted'", (name,)).fetchone()
    e.require(row and row["alias"] == "west", "wait for replacement")
    pilot.check_failover(db, name, row, "north")
    original = db.execute("SELECT * FROM leases WHERE name=? AND gen=1", (name,)).fetchone()
    e.require(db.execute("SELECT 1 FROM starts WHERE at BETWEEN ? AND ?",
                         (original["started"], row["started"])).fetchone(), "restart missing")


def advance(db, now):
    opts = fleet.settings(db)
    if opts.get("finished"):
        return True
    states = dict(db.execute("SELECT name,state FROM tasks"))
    e.require(set(states.values()) <= {"held", "queued", "active", "paused", "accepted"},
              "stop after a task loss")

    def save():
        db.execute("UPDATE pool SET settings=?", (e.encode(opts),))

    def release(names):
        for name in names:
            if states[name] == "held":
                fleet.control(db, "release", name)

    for block in plan.blocks():
        names = [cfg["campaign"] for _, cfg in block]
        if any(states[n] != "accepted" for n in names):
            if opts.get("block") != names:
                opts["block"] = names
                save()
                release(names)
                print("Block", names[0], flush=True)
            return False

    opts.pop("block", None)
    windows = opts.setdefault("windows", [])
    for size in plan.ORDER:
        if any(w["size"] == size for w in windows):
            continue
        if opts.get("arm") != size:
            opts.update(arm=size, started=now)
            save()
            print("Window", size, now, flush=True)
        names = [cfg["campaign"] for cfg in plan.stream(size)]
        if now < opts["started"] + plan.WINDOW:
            wanted = max(0, size-sum(states[n] == "queued" for n in names))
            release([n for n in names if states[n] == "held"][:wanted])
            return False
        for n in names:
            if states[n] == "queued":
                fleet.control(db, "pause", n)
        if any(states[n] == "active" for n in names):
            return False
        windows.append(dict(size=size, start=opts["started"], drained=now))
    opts["finished"] = now
    save()
    return True


def drive(root, original):
    with h.single_worker(root), closing(fleet.connect(root)) as db:
        check_plan(db)
        opts = fleet.settings(db)
        e.require(receipt.revision(e.identity()) == opts["revision"])
        check_recovery(db)
        pilot.original_receipt(db, original, plan.RECOVERY)
        check_workers(db, None if "arm" in opts else time.time())
        while not (root / "paused").exists():
            with h.transaction(db):
                e.require(not db.execute(
                    "SELECT 1 FROM workers WHERE activity IN ('budget','local-limit')"
                ).fetchone(), "worker limit")
                if advance(db, time.time()):
                    print("Drained. Run the independent audit.")
                    return
            time.sleep(2)


def main():
    if os.name != "nt":
        os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("prepare", "join", "work", "rehearse", "drive"))
    cli.add_argument("root", type=Path)
    cli.add_argument("--alias", choices=plan.HOSTS)
    cli.add_argument("--host")
    cli.add_argument("--port", type=int, default=8769)
    cli.add_argument("--pin")
    cli.add_argument("--original", type=Path)
    args = cli.parse_args()
    root = args.root
    if args.action == "drive":
        if not args.original:
            cli.error("--original required")
        return drive(root, args.original)
    if args.action in ("work", "rehearse"):
        client = agent.read(root / "worker.json")
        alias = client["alias"]
        e.require(alias in plan.HOSTS and client["info"]["identity"] == e.identity())
        e.require(sorted(client["info"]["caps"]["allowed"]) ==
                  sorted(map(e.digest, plan.allowed(alias))), "allowlist")
        if args.action == "rehearse":
            e.require(alias == "north" and not any(root.glob("job-*")), "fresh north only")
            with h.single_worker(root):
                e.require(agent.cycle(root, client, defer=True) == "delivered")
                box = root / f"job-{plan.RECOVERY}-1" / "outbox.json"
                e.require(agent.read(box)["state"] == "finished")
                print("Original outbox retained. Restart the private pool.")
            return
        return agent.run(root, False)
    if not args.host:
        cli.error("--host required")
    e.require(shutil.disk_usage(e.ROOT).free >= 16*1024**3, "disk")
    if args.action == "join":
        if not (args.alias and args.pin):
            cli.error("--alias and --pin required")
        return sustained.join(root, args.alias, args.host, args.port, args.pin,
                              definitions=plan.allowed(args.alias), disk=plan.GROUP_LIMITS["disk_mib"])
    with slot.exclusive():
        sustained.prepare(root, args.host, args.port, study=plan)


if __name__ == "__main__":
    main()
