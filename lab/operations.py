"""Project private supervisor samples and stock receipts into loopback-only activity cards."""
import argparse
from datetime import datetime
import json
from pathlib import Path
import re
import time

from . import activity, evidence as e, telemetry

PHASES = ("6a.2", "6b.1", "7c.2", "7c.2b", "7c.3", "7d", "E8.1")
NODES = ("north", "west", "south")
STATES = ("waiting", "running", "paused", "failed", "finished", "recorded", "interrupted")
FIELDS = ("node", "study", "state", "since", "at", "done", "total", "wait", "disk", "reads", "writes")


def validate(row):
    e.require(type(row) is dict and set(row) == set(FIELDS), "journal schema")
    e.require(row["node"] in NODES and row["study"] in PHASES and row["state"] in STATES, "scope")
    for field in FIELDS[3:]:
        value = row[field]
        if value is None and field in ("disk", "reads", "writes", "wait"):
            continue
        e.require(type(value) is int and 0 <= value < 2**50, "number")
    e.require(0 < row["since"] <= row["at"] < 10**10
              and (row["wait"] or 0) <= row["at"]-row["since"]
              and 0 < row["total"] <= 10**8 and row["done"] <= row["total"]
              and (row["state"] not in ("finished", "recorded") or row["done"] == row["total"]),
              "progress")
    return row


def manager(status, sampled=None):
    def epoch(key):
        stamp = datetime.fromisoformat(status[key])
        e.require(stamp.tzinfo is not None, "timezone")
        return int(stamp.timestamp())

    state = status["state"]
    if state == "finished":
        e.require(type(status["exit_code"]) is int and status["exit_code"] == 0, "failed job")
    start = epoch("started")
    end = epoch("ended") if status.get("ended") else sampled
    e.require(end is not None, "heartbeat required")
    e.require(state == "running" or status.get("ended"), "missing completion")
    return start, end, "interrupted" if state == "stopped" else state, int(state == "finished"), 1


def restart(path, since):
    e.require(path.stat().st_size <= 16384, "receipt bound")
    info = activity.diagnose(path, unit="sync-8", cost=True)
    state = info["state"]
    if state == "awaiting verification":
        state = "recorded"
    elif state in ("unknown", "gap", "busy", "active"):
        state = "interrupted"
    else:
        e.require(state in ("incomplete", "empty"), "not a measurement")
        state = "running"
    return since, int(path.stat().st_mtime), state, info["completed"], 24


def record(folder, node, study, observation, *, wait=None, disk=None, reads=None, writes=None):
    """Single controller writer. Values are observed MiB, never device estimates."""
    since, at, state, done, total = observation
    row = validate(dict(node=node, study=study, state=state, since=since, at=at, done=done,
                        total=total, wait=wait, disk=disk, reads=reads, writes=writes))
    folder.mkdir(parents=True, exist_ok=True)
    path = folder/f"{node}-{since}.json"
    if path.exists():
        old = read(path)
        e.require(old["state"] in ("running", "waiting", "paused") and old["study"] == study
                  and old["total"] == total and old["done"] <= done and old["at"] <= at,
                  "non-monotone observation")
    telemetry.write(path, row)


def read(path):
    with path.open("rb") as stream:
        raw = stream.read(4097)
    e.require(len(raw) <= 4096, "oversize observation")
    row = validate(json.loads(raw))
    e.require(path.name == f"{row['node']}-{row['since']}.json", "observation identity")
    return row


def project_job(row, cause=None):
    """Emit one bounded status card. Never copy a supervisor record wholesale."""
    from . import dashboard
    validate(row)
    e.require(row["study"] in dashboard.JOB_PHASES and (cause is None or cause in dashboard.JOB_CAUSES),
              "unreviewed job or reason")
    e.require(row["total"] <= 10**7, "status count limit")
    card = {k:row[k] for k in ("study", "since", "at", "state", "done", "total", "wait")}
    return dict(card, cause=cause)


def history(folder):
    rows = []
    for path in folder.iterdir():
        if re.fullmatch(r"(north|west|south)-[0-9]{1,10}\.json", path.name):
            e.require(len(rows) < 128, "history full")
            rows.append(read(path))
    return sorted(rows, key=lambda r: (r["at"], r["since"]), reverse=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("folder", type=Path)
    cli.add_argument("node", choices=NODES)
    cli.add_argument("study", choices=PHASES)
    src = cli.add_mutually_exclusive_group(required=True)
    src.add_argument("--manager", type=Path)
    src.add_argument("--restart", type=Path)
    cli.add_argument("--since", type=int)
    cli.add_argument("--wait", type=int)
    cli.add_argument("--signal", type=Path, help="write the reviewed job fields for private telemetry")
    cli.add_argument("--cause", help="fixed category for a deferral or interruption")
    cli.add_argument("--follow", action="store_true", help="observe a local copy until a terminal event")
    args = cli.parse_args()
    if args.cause and not args.signal:
        cli.error("--cause requires --signal")
    previous = None
    while True:
        if args.manager:
            with args.manager.open("rb") as stream:
                raw = stream.read(4097)
            e.require(len(raw) <= 4096, "manager record size")
            observation = manager(json.loads(raw), int(args.manager.stat().st_mtime))
        else:
            e.require(args.study in ("7c.2", "7c.2b") and args.since is not None, "missing boot time")
            observation = restart(args.restart, args.since)
        if previous != observation:
            record(args.folder, args.node, args.study, observation, wait=args.wait)
            if args.signal:
                row = read(args.folder/f"{args.node}-{observation[0]}.json")
                telemetry.write(args.signal, project_job(row, args.cause))
            previous = observation
        if not args.follow or observation[2] != "running":
            break
        time.sleep(5)
