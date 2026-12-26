"""Read-only, deterministic pool projection. Derive online status in the browser."""

from datetime import datetime, timezone
import ipaddress
import json

from . import evidence as e, fleet


def stamp(seconds):
    return datetime.fromtimestamp(seconds, timezone.utc).isoformat(timespec="milliseconds")


def project(db, index, assignments):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='pool'").fetchone():
        return None
    options = fleet.settings(db)
    loopback = ipaddress.IPv4Address(options["host"]).is_loopback
    states = {"queued", "paused", "accepted", "expired", "invalid", "failed", "cancelled",
              "revoked", "active", "idle", "incompatible", "fenced", "budget", "local-limit",
              "stop", "late", "revoke", "duplicate", "conflict", "pause", "resume", "enrolled", "invited"}
    labels, groups, workers = {}, {}, []
    for row in db.execute("SELECT * FROM workers ORDER BY rowid"):
        group = groups.setdefault(row["physical"], len(groups) + 1)
        os_name = "Pending"
        if row["info"]:
            os_name = json.loads(row["info"])["identity"]["build"]["os"]
            e.require(os_name in ("windows", "linux", "macos"))
        prefix = "Loopback" if loopback else "Pool"
        alias = f"{prefix} {index} · {os_name.title()} {len(labels)+1}"
        labels[row["alias"]] = alias
        state = "revoked" if row["revoked"] else row["activity"] or "invited"
        e.require(state in states)
        workers.append(dict(machine=alias, group=group, activity=state,
                            seen=stamp(row["seen"]) if row["seen"] else None))
    tasks = []
    for row in db.execute("SELECT * FROM tasks ORDER BY rowid"):
        e.require(row["state"] in states)
        tasks.append(dict(name=fleet.label(row["name"]), state=row["state"],
                          total=len(json.loads(row["spec"])["jobs"])))
    leases = []
    for row in db.execute("SELECT * FROM leases ORDER BY rowid"):
        machine = labels[row["alias"]]
        name = fleet.label(row["name"])
        if row["state"] == "accepted":
            assignments[name] = machine
        e.require(row["state"] in states)
        leases.append(dict(name=name, machine=machine, generation=int(row["gen"]), state=row["state"],
                           progress=int(row["progress"]), expires=stamp(row["expires"]),
                           seconds=float(json.loads(row["cost"])["seconds"])))
    log = []
    for row in db.execute("SELECT * FROM ledger ORDER BY seq"):
        e.require(row["state"] in states)
        log.append(dict(time=stamp(row["at"]), name=fleet.label(row["name"]) if row["name"] else None,
                        generation=int(row["gen"]) if row["gen"] else None,
                        machine=labels.get(row["alias"]), state=row["state"]))
    return dict(loopback=loopback, workers=workers, tasks=tasks, leases=leases, log=log,
                ttl=int(options["ttl"]), remaining={k: float(v) for k, v in fleet.remaining(db).items()
                                                    if k in fleet.UNITS})
