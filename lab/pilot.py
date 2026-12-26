"""Generate the private two-host rehearsal and check its journal without combining timings."""

import argparse
import ipaddress
from contextlib import closing
from pathlib import Path
import sqlite3

from . import evidence as e, fleet, history, public, study


def definitions():
    # Keep both calibration populations independent even for identical workloads.
    for alias, workload in (("north-repeat", "repeat"), ("south-shuffle", "shuffle"),
                            ("north-mixed", "mixed"), ("south-mixed", "mixed")):
        yield study.definition(workload) | dict(campaign=alias)
    yield study.definition("shift-after") | dict(campaign="failover")


def audit(db):
    e.require(not ipaddress.IPv4Address(fleet.settings(db)["host"]).is_loopback, "loopback pilot")
    groups, hosts = set(), set()
    for cfg in definitions():
        name = cfg["campaign"]
        lease = db.execute("SELECT * FROM leases WHERE name=? AND state='accepted'", (name,)).fetchone()
        e.require(lease, "missing accepted " + name)
        local = history.History(db, name)
        e.require(local.config == cfg and local.control == "finished", "changed campaign")
        view = public.project(local, "local")
        if name == "failover":
            lost = db.execute("SELECT * FROM leases WHERE name=? AND state='expired' AND gen=1", (name,)).fetchone()
            e.require(lost and lost["physical"] != lease["physical"] and lease["gen"] == 2, "expiry")
            e.require(db.execute("SELECT 1 FROM ledger WHERE name=? AND gen=1 AND state='late'",
                                 (name,)).fetchone(), "late")
            continue
        e.require(name.startswith(lease["alias"] + "-"), "wrong worker")
        if cfg["workload"] == "mixed":
            groups.add(lease["physical"])
            hosts.add(local.plan["identity"]["host"])
            for a in view["attempts"]:
                if a["stage"] != "comparison" or a["candidate"] not in ("window-32", "resident-2q"):
                    continue
                stats = {s["metric"]: s for s in a["scores"]}
                if stats["file_bytes"]["count"] == 5:
                    print(name, a["depth"], a["candidate"], "vs", a["reference"],
                          *(round(stats[k]["median"], 2) for k in
                            ("file_bytes", "A_p99_ns", "A_requests_per_second")), a["decision"])
    e.require(len(groups) == len(hosts) == 2, "need distinct resource groups and host profiles")
    print("Journal checks passed. Physical separation requires operator confirmation.")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("action", choices=("prepare", "audit"))
    cli.add_argument("directory", type=Path)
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


if __name__ == "__main__":
    main()
