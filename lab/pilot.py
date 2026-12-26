"""Generate the private two-host rehearsal and check its journal without combining timings."""

import argparse
import ipaddress
import json
import tempfile
from contextlib import closing
from pathlib import Path
import sqlite3

from . import evidence as e, fleet, history, public, receipt, study


def definitions():
    # Keep both calibration populations independent even for identical workloads.
    for alias, workload in (("north-repeat", "repeat"), ("south-shuffle", "shuffle"),
                            ("north-mixed", "mixed"), ("south-mixed", "mixed")):
        yield study.definition(workload) | dict(campaign=alias)
    yield study.definition("shift-after") | dict(campaign="failover")


def check_failover(db, name, lease, original):
    """Receipt order comes from the coordinator, independent of worker clocks."""
    lost = db.execute("SELECT * FROM leases WHERE name=? AND state='expired' AND gen=1", (name,)).fetchone()
    e.require(lost and lost["alias"] == original and lost["physical"] != lease["physical"]
              and lease["gen"] == 2, "expiry")
    events = db.execute("""SELECT seq, state, alias, gen, digest FROM ledger
                           WHERE name=? ORDER BY seq""", (name,)).fetchall()
    scored = [r for r in events if r["state"] == "accepted"]
    e.require(len(scored) == 1 and scored[0]["alias"] == lease["alias"] and scored[0]["gen"] == 2
              and scored[0]["digest"] == lease["receipt"], "acceptance")
    e.require(any(r["state"] == "late" and r["gen"] == 1 and r["alias"] == original
                  and r["seq"] > scored[0]["seq"] and r["digest"]
                  and r["digest"] != e.digest({"state": "lost"}) for r in events),
              "missing late result after acceptance")


def original_receipt(db, path):
    """Verify every original member in isolation without importing a second score."""
    proof = json.loads(path.read_bytes())
    spec = json.loads(db.execute("SELECT spec FROM tasks WHERE name='failover'").fetchone()[0])
    identity = json.loads(db.execute("SELECT info FROM workers WHERE alias='north'").fetchone()[0])["identity"]
    e.require(db.execute("""SELECT 1 FROM ledger WHERE name='failover' AND gen=1
                            AND alias='north' AND state='late' AND digest=?""",
                         (e.digest(proof),)).fetchone(), "wrong late receipt")
    with tempfile.TemporaryDirectory() as tmp, closing(history.connect(Path(tmp))) as isolated:
        receipt.evaluate(isolated, spec, identity, proof)
    print("Late outbox matches the ledger and passed independent verification.")


def audit(db):
    e.require(not ipaddress.IPv4Address(fleet.settings(db)["host"]).is_loopback, "loopback pilot")
    machines = {}
    results = []
    for cfg in definitions():
        name = cfg["campaign"]
        lease = db.execute("SELECT * FROM leases WHERE name=? AND state='accepted'", (name,)).fetchone()
        e.require(lease, "missing accepted " + name)
        local = history.History(db, name)
        e.require(local.config == cfg and local.control == "finished" and local.jobs
                  and len(local.latest) == len(local.jobs)
                  and all(a["state"] == "accepted" for a in local.latest.values()), "incomplete campaign")
        view = public.project(local, "local")
        alias = "south" if name == "failover" else name.split("-")[0]
        machine = (lease["physical"], local.plan["identity"]["host"])
        e.require(lease["alias"] == alias and machines.setdefault(alias, machine) == machine,
                  "wrong worker")
        if name == "failover":
            check_failover(db, name, lease, "north")
        elif cfg["workload"] == "mixed":
            pending = {(depth, policy) for depth in cfg["depths"] for policy in ("window-32", "resident-2q")}
            for a in view["attempts"]:
                key = a["depth"], a["candidate"]
                if a["state"] != "accepted" or a["stage"] != "comparison" or key not in pending:
                    continue
                stats = {s["metric"]: s for s in a["scores"]}
                if stats["file_bytes"]["count"] == cfg["pairs"]:
                    pending.remove(key)
                    results.append((name, *key, "vs", a["reference"],
                                    *(round(stats[k]["median"], 2) for k in
                                      ("file_bytes", "A_p99_ns", "A_requests_per_second")), a["decision"]))
            e.require(not pending, "missing mixed comparisons")
    e.require(all(a != b for a, b in zip(machines["north"], machines["south"])),
              "need distinct resource groups and host profiles")
    for row in results:
        print(*row)
    print("Journal checks passed. Physical separation requires operator confirmation.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("prepare", "audit"))
    cli.add_argument("directory", type=Path)
    cli.add_argument("--outbox", type=Path)
    args = cli.parse_args()
    if args.action == "prepare":
        args.directory.mkdir(parents=True)
        for cfg in definitions():
            history.validate(cfg)
            (args.directory / (cfg["campaign"] + ".json")).write_text(e.encode(cfg), encoding="utf-8")
    else:
        uri = (args.directory / "history.sqlite").resolve().as_uri() + "?mode=ro"
        with closing(sqlite3.connect(uri, uri=True)) as db:
            db.row_factory = sqlite3.Row
            db.execute("BEGIN")
            audit(db)
            if args.outbox:
                original_receipt(db, args.outbox)


if __name__ == "__main__":
    main()
