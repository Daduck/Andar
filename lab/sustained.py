"""Stage the preregistered E6 window on the private pull service."""
import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import shutil
import time

from . import agent, endurance as plan, evidence as e, fleet, history as h, pool, receipt, slot


def prepare(root, host, port, *, study=plan):
    budget = study.GROUP_LIMITS
    groups = len(study.HOSTS)
    recovery = getattr(study, "RECOVERY", None)
    if not (root / "history.sqlite").exists():
        args = ["--root", str(root), "init", "--host", host, "--port", str(port), "--ttl", "120"]
        for key, n in budget.items():
            args.extend(["--"+key.replace("_", "-"), str(n*groups)])
        pool.operator(pool.parser().parse_args(args))
    with closing(fleet.connect(root)) as db:
        options = fleet.settings(db)
        e.require(options["revision"] == receipt.revision(e.identity()) and
                  options["budget"] == {k: v*groups for k, v in budget.items()} and
                  options["ttl"] == 120 and (options["host"], options["port"]) == (host, port))
        e.require(not db.execute("SELECT 1 FROM leases").fetchone(), "already started")
        with h.transaction(db):
            db.execute("CREATE TABLE IF NOT EXISTS contacts(at REAL, alias TEXT, state TEXT)")
            options["group_budget"] = budget
            if recovery:
                options["scale"] = True
                db.execute("CREATE TABLE IF NOT EXISTS overhead(at REAL, operation TEXT, seconds REAL)")
                db.execute("CREATE TABLE IF NOT EXISTS starts(at REAL)")
            db.execute("UPDATE pool SET settings=?", (e.encode(options),))
        memo = {}
        for host, cfg in study.schedule():
            name = cfg["campaign"]
            row = db.execute("SELECT * FROM tasks WHERE name=?", (name,)).fetchone()
            if row:
                e.require(row["state"] == ("queued" if name == recovery else "held") and row["target"] == host and
                          json.loads(row["spec"])["config"] == cfg)
                continue
            key = e.digest(dict(cfg, campaign="fixed", purpose="matched"
                                if cfg.get("purpose") in ("solo", "dual") else cfg.get("purpose")))
            if key not in memo:
                print("Preparing", name, flush=True)
                memo[key] = receipt.prepare(cfg)
            with h.transaction(db):
                fleet.queue(db, dict(memo[key], config=cfg), host, retries=int(name == recovery),
                            held=name != recovery)
        print("Prepared", len(study.definitions()), "reviewed tasks")


def allowed(alias):
    return [cfg for target, cfg in plan.schedule() if target in (None, alias)]


def join(root, alias, host, port, pin, *, definitions=None, disk=None):
    directory = root / "definitions"
    directory.mkdir(mode=0o700, exist_ok=True)
    paths = []
    for cfg in allowed(alias) if definitions is None else definitions:
        path = directory / (cfg["campaign"] + ".json")
        if path.exists():
            e.require(agent.read(path) == cfg)
        else:
            path.write_text(e.encode(cfg), encoding="utf-8")
        paths.append(str(path))
    pool.operator(pool.parser().parse_args(["--root", str(root), "join", alias, "--host", host,
        "--port", str(port), "--pin", pin, "--allow", *paths, "--lanes", "17",
        "--memory-mib", "2048", "--seconds", "7200", "--cpu-seconds", "122400",
        "--disk-mib", str(disk or plan.GROUP_LIMITS["disk_mib"]), "--trials", "230"]))


def check_workers(db, now=None):
    identities = []
    for alias in plan.HOSTS:
        row = db.execute("SELECT * FROM workers WHERE alias=? AND revoked=0", (alias,)).fetchone()
        e.require(row and row["info"], "enroll both workers")
        if now is not None:
            e.require(row["seen"] and 0 <= now-row["seen"] < 60 and
                      row["activity"] in ("idle", "active", "accepted", "incompatible"),
                      "start both workers and wait for a recent poll")
        info = json.loads(row["info"])
        e.require(sorted(info["caps"]["allowed"]) == sorted(map(e.digest, allowed(alias))), "allowlist")
        identities.append((row["physical"], info["identity"]["host"]))
    e.require(all(a != b for a, b in zip(*identities)), "distinct groups and identities required")


def advance(db, now):
    opts = fleet.settings(db)
    if opts.get("finished"):
        return True
    states = {r["name"]: r["state"] for r in db.execute("SELECT name,state FROM tasks")}
    e.require(set(states) == plan.definitions().keys(), "incomplete plan")
    e.require(set(states.values()) <= {"held", "queued", "active", "paused", "accepted"},
              "stop after a task loss")

    def release(names):
        for name in names:
            if states[name] == "held":
                fleet.control(db, "release", name)
                print("Released", name, flush=True)

    for block in plan.blocks():
        names = [c["campaign"] for _, c in block]
        if any(states[n] != "accepted" for n in names):
            release(names)
            return False

    primary = [n for n in states if n.startswith("primary-")]
    confirmations = [n for n in states if n.startswith("confirmation-")]
    probes = [n for n in states if n.startswith("probe-")]
    if "started" not in opts:
        opts["started"] = now
        db.execute("UPDATE pool SET settings=?", (e.encode(opts),))
        print("Window opened", now, flush=True)
    release(primary)
    if all(states[n] == "accepted" for n in primary):
        release(confirmations)
    # Pinned work precedes probes in queue order. Maintain one spare
    # claim per group so a faster peer need not wait for the other.
    if now < opts["started"] + plan.WINDOW:
        wanted = max(0, 2-sum(states[n] == "queued" for n in probes))
        release([n for n in probes if states[n] == "held"][:wanted])
        return False
    # Withdraw unused probes. No expiry or failure is counted as coverage.
    for n in probes:
        if states[n] == "queued":
            fleet.control(db, "pause", n)
    if (all(states[n] == "accepted" for n in primary + confirmations)
            and all(states[n] in ("accepted", "held", "paused", "queued") for n in probes)):
        opts["finished"] = now
        db.execute("UPDATE pool SET settings=?", (e.encode(opts),))
        return True
    return False


def drive(root):
    with h.single_worker(root), closing(fleet.connect(root)) as db:
        check_workers(db, time.time())
        e.require(fleet.settings(db).get("group_budget") == plan.GROUP_LIMITS)
        expected = {cfg["campaign"]: (host, cfg) for host, cfg in plan.schedule()}
        for name, target, spec, retries in db.execute("SELECT name,target,spec,retries FROM tasks"):
            e.require(expected[name] == (target, json.loads(spec)["config"]) and retries == 0)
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
    cli.add_argument("action", choices=("prepare", "join", "work", "drive"))
    cli.add_argument("root", type=Path)
    cli.add_argument("--alias", choices=plan.HOSTS)
    cli.add_argument("--host")
    cli.add_argument("--port", type=int, default=8768)
    cli.add_argument("--pin")
    args = cli.parse_args()
    root = args.root
    if args.action == "drive":
        return drive(root)
    if args.action == "work":
        client = agent.read(root / "worker.json")
        e.require(client["alias"] in plan.HOSTS and client["info"]["identity"] == e.identity())
        e.require(sorted(client["info"]["caps"]["allowed"]) ==
                  sorted(map(e.digest, allowed(client["alias"]))), "allowlist")
        return agent.run(root, False)
    if not args.host:
        cli.error("--host required")
    e.require(shutil.disk_usage(e.ROOT).free >= 16*1024**3, "disk")
    if args.action == "join":
        if not (args.alias and args.pin):
            cli.error("--alias and --pin required")
        return join(root, args.alias, args.host, args.port, args.pin)
    with slot.exclusive():
        prepare(root, args.host, args.port)


if __name__ == "__main__":
    main()
