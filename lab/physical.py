"""Run a fixed replication plan through the ordinary private pull service."""

import argparse
from contextlib import closing
import json
import os
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import time

from . import agent, evidence as e, fleet, history as h, pool, public, receipt, replica, slot

HOSTS = ("north", "south")


def throughput(block, mode, index):
    cfg = agent.read(e.ROOT / "experiments/local.json")
    first = 720000 + 8 * block + 4 * index
    cfg.update(campaign=f"batch-{block}-{mode}-{index}", seeds=list(range(first, first + 4)))
    cfg["limits"].update(seconds=150, cpu_seconds=300, disk_mib=160, trials=6)
    return cfg


def stages():
    """Each tuple is a barrier. A slow worker cannot spill into the next block."""
    for block in range(5):
        modes = ("serial", "parallel")
        for mode in reversed(modes) if block % 2 else modes:
            both = [(host, throughput(block, mode, i)) for i, host in enumerate(HOSTS)]
            if mode == "serial":
                for item in reversed(both) if block % 2 else both:
                    yield [item]
            else:
                yield both
    for confirm, names in [(False, replica.PRIMARY), (True, replica.CONFIRM)]:
        yield [(host, replica.definition(f"panel-{int(confirm)}-{i}-{j}", name, confirm))
               for i, name in enumerate(names) for j, host in enumerate(HOSTS)]


def screen(root):
    root.mkdir(mode=0o700, parents=True)
    data = {}
    for policy in replica.POLICIES:
        cmd = [e.BENCH, "__reuse", policy, str(replica.DEVELOPMENT), "transition"]
        raw = subprocess.check_output(cmd, timeout=180)
        e.require(raw == subprocess.check_output(cmd, timeout=180), "replay")
        rows = data[policy] = json.loads(raw)
        e.require(len(rows) == 66)
        for key, row in rows.items():
            cap = int(key.split("/")[1]) * 1024
            e.require(row["policy"] == policy and 0 <= row["cache_bytes"] <= cap
                      and row["cache_bytes"] == row["metadata_and_flights_bytes"] + 8192*row["slots"]
                      and row["source_bytes"] == (row["a_misses"] + row["b_misses"])*8192)
        (root / (policy + ".json")).write_bytes(raw)
    costs = ("cache_bytes", "metadata_and_flights_bytes")
    logical = {p: {k: {m: v for m, v in row.items() if m not in costs}
                   for k, row in rows.items()} for p, rows in data.items()}
    manifest = dict(identity=e.identity(), raw=e.digest(data), logical=e.digest(logical))
    (root / "manifest.json").write_text(e.encode(manifest), encoding="utf-8")
    print("330 predictions checked twice", manifest["raw"], manifest["logical"])


def definitions(root, host):
    paths = []
    root.mkdir(exist_ok=True, mode=0o700, parents=True)
    for stage in stages():
        for target, cfg in stage:
            if host == target:
                h.validate(cfg)
                path = root / (cfg["campaign"] + ".json")
                if path.exists():
                    e.require(e.encode(agent.read(path)) == e.encode(cfg), "changed policy")
                else:
                    with path.open("x", encoding="utf-8") as out:
                        out.write(e.encode(cfg))
                paths.append(path)
    return paths


def prepare(root):
    """Compute each independent input once. Do all setup before granting work."""
    with closing(fleet.connect(root)) as db:
        e.require(not db.execute("SELECT 1 FROM tasks").fetchone(), "use an empty pool")
        e.require(fleet.settings(db)["revision"] == receipt.revision(e.identity()), "build")
        memo = {}
        tasks = []
        for stage in stages():
            for target, cfg in stage:
                key = e.digest(dict(cfg, campaign="fixed"))
                if key not in memo:
                    print("Preflight", cfg["campaign"], flush=True)
                    memo[key] = receipt.prepare(cfg)
                tasks.append((target, dict(memo[key], config=cfg)))
        with h.transaction(db):
            for target, spec in tasks:
                fleet.queue(db, spec, target, retries=0, held=True)


def advance(db, plan):
    workers = db.execute("""SELECT physical,info FROM workers WHERE alias IN ('north','south')
                            AND token IS NOT NULL AND revoked=0""").fetchall()
    e.require(len({r["physical"] for r in workers}) == 2
              and len({json.loads(r["info"])["identity"]["host"] for r in workers}) == 2,
              "enroll both physical groups")
    rows = {r["name"]: r for r in db.execute("SELECT name,target,state FROM tasks")}
    for stage in plan:
        pending = []
        for target, cfg in stage:
            row = rows[cfg["campaign"]]
            e.require(row["target"] == target, "wrong panel")
            e.require(row["state"] in ("held", "paused", "queued", "active", "accepted"),
                      "stopped after an incomplete campaign")
            if row["state"] == "held":
                spec = db.execute("SELECT spec FROM tasks WHERE name=?", (row["name"],)).fetchone()
                e.require(json.loads(spec[0])["config"] == cfg, "wrong panel")
                pending.append(row["name"])
        if pending:
            for name in pending:
                fleet.control(db, "release", name)
            print("Released", *pending, flush=True)
        if any(rows[c["campaign"]]["state"] != "accepted" for _, c in stage):
            return False
    return True


def drive(root):
    plan = list(stages())
    with closing(fleet.connect(root)) as db, h.single_worker(root):
        while not (root / "paused").exists():
            try:
                with h.transaction(db):
                    if advance(db, plan):
                        print("All receipts accepted")
                        return
            except sqlite3.OperationalError as exc:
                if not h.busy(exc):
                    raise
            time.sleep(.5)


def audit(root, partial=False):
    """Reconstruct the accepted envelopes, replay in isolation and verify ordering."""
    with h.review_copy(root) as snapshot:
        replay(snapshot, partial)


def replay(root, partial):
    from statistics import median, quantiles
    uri = (root / "history.sqlite").resolve().as_uri() + "?mode=ro"
    results = {}
    previous = 0
    with tempfile.TemporaryDirectory() as tmp, closing(h.connect(Path(tmp))) as isolated, \
            closing(sqlite3.connect(uri, uri=True)) as db:
        db.row_factory = sqlite3.Row
        db.execute("BEGIN")
        log = {(r["name"], r["state"]): r["at"] for r in db.execute("SELECT * FROM ledger")}
        hosts = {}
        extra = [(host, replica.supplement(i)) for i, host in enumerate(HOSTS)]
        names = {r[0] for r in db.execute("SELECT name FROM tasks")}
        supplemental = names == {c["campaign"] for _, c in extra}
        plan = [extra] if supplemental else list(stages())
        e.require(names == {c["campaign"] for stage in plan for _, c in stage}, "unexpected tasks")
        for stage in plan:
            for target, cfg in stage:
                name = cfg["campaign"]
                row = db.execute("""SELECT * FROM leases JOIN tasks USING(name)
                                    WHERE name=? AND leases.state='accepted'""", (name,)).fetchone()
                if not row and partial:
                    state = db.execute("SELECT state FROM tasks WHERE name=?", (name,)).fetchone()
                    e.require(state and state[0] in ("held", "queued", "paused", "active", "expired",
                                                   "cancelled", "invalid", "failed", "revoked"),
                              "missing task or inconsistent receipt")
                    print("Outstanding", name, state[0])
                    continue
                e.require(row and row["gen"] == 1 and row["alias"] == row["target"] == target,
                          "missing accepted " + name)
                local = h.History(db, name)
                spec = json.loads(row["spec"])
                e.require(local.config == spec["config"] == cfg)
                proof = receipt.pack(local, local.events[-1]["payload"]["size"])
                e.require(e.digest(proof) == row["receipt"], "receipt digest")
                identity = local.plan["identity"]
                machine = (row["physical"], identity["host"])
                e.require(hosts.setdefault(target, machine) == machine)
                with h.transaction(isolated):
                    receipt.evaluate(isolated, spec, identity, proof)
                begin, end = log[name, "active"], log[name, "accepted"]
                e.require(previous <= begin < end, "stage order or clock change")
                results[name] = (begin, end, local.seconds, local.trials)
            ends = [results[c["campaign"]][1] for _, c in stage if c["campaign"] in results]
            if len(ends) != len(stage):
                previous = float("inf")
            else:
                previous = max(ends)
        if not partial or len(hosts) == 2:
            e.require(len(hosts) == 2 and all(a != b for a, b in zip(*hosts.values())), "physical groups")
    changes = []
    for block in range(0 if supplemental else 5):
        times = {}
        for mode in ("serial", "parallel"):
            names = [throughput(block, mode, i)["campaign"] for i in range(2)]
            if partial and any(name not in results for name in names):
                print("Partial audit only. Throughput checks outstanding.")
                return
            two = [results[name] for name in names]
            overlap = min(r[1] for r in two) - max(r[0] for r in two)
            e.require((overlap > 0) == (mode == "parallel"), "overlap")
            times[mode] = max(r[1] for r in two) - min(r[0] for r in two)
            print(block, mode, "jobs/h", round(8 * 3600 / times[mode], 1),
                  "worker seconds", round(sum(r[2] for r in two), 2))
        changes.append(100 * (times["serial"] / times["parallel"] - 1))
    if changes:
        print("Paired jobs/h change", changes, "median", median(changes),
              "quartiles", quantiles(changes, method="inclusive"))
    else:
        print("Supplement only")
    view = public.snapshot([root])
    e.require(view == public.snapshot([root]), "unstable export")
    print("Partial audit only" if partial else "Verified", len(results), "campaigns",
          sum(r[3] for r in results.values()), "attempts")


def main():
    if os.name != "nt":
        os.umask(0o077)
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("screen", "prepare", "join", "drive", "work", "audit",
                                        "inspect", "supplement"))
    cli.add_argument("root", type=Path)
    cli.add_argument("--alias", choices=HOSTS)
    cli.add_argument("--host")
    cli.add_argument("--pin")
    args = cli.parse_args()
    root = args.root
    if args.action in ("audit", "inspect"):
        return audit(root, partial=args.action == "inspect")
    if args.action == "supplement":
        root.mkdir(parents=True, mode=0o700)
        for i in range(2):
            cfg = replica.supplement(i)
            h.validate(cfg)
            (root / f"extra-{i}.json").write_text(e.encode(cfg), encoding="utf-8")
        return
    if args.action == "drive":
        return drive(root)
    if args.action == "join":
        if not (args.alias and args.host and args.pin):
            cli.error("join requires --alias, --host and --pin")
        allow = root / "definitions"
        paths = definitions(allow, args.alias)
        return pool.operator(pool.parser().parse_args([
            "--root", str(root), "join", args.alias, "--host", args.host, "--pin", args.pin,
            "--lanes", "17", "--memory-mib", "2048", "--seconds", "10800",
            "--cpu-seconds", "183600", "--disk-mib", "11776", "--trials", "185",
            "--allow", *map(str, sorted(paths))]))
    if args.action == "work":
        client = agent.read(root / "worker.json")
        alias = client["alias"]
        allowed = [e.digest(c) for stage in stages() for host, c in stage if host == alias]
        e.require(alias in HOSTS and sorted(allowed) == sorted(client["info"]["caps"]["allowed"]),
                  "expected frozen worker allowlist")
        return agent.run(root, False, until=len(allowed))
    with slot.exclusive():
        if args.action == "screen":
            return screen(root)
        prepare(root)


if __name__ == "__main__":
    main()
