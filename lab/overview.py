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
    states = {"held", "queued", "paused", "accepted", "expired", "invalid", "failed", "cancelled",
              "revoked", "active", "idle", "incompatible", "fenced", "budget", "local-limit",
              "stop", "late", "revoke", "duplicate", "conflict", "pause", "resume", "enrolled", "invited"}
    labels, groups, workers = {}, {}, []
    for row in db.execute("SELECT * FROM workers ORDER BY rowid"):
        group = groups.setdefault(row["physical"], len(groups) + 1)
        os_name = "Pending"
        capacity = None
        if row["info"]:
            info = json.loads(row["info"])
            os_name = info["identity"]["build"]["os"]
            caps = info["caps"]
            if "ram" in caps:
                fields = ("lanes", "cpus", "ram", "memory_mib", "disk_mib")
                e.require(all(type(caps[k]) is int and caps[k] > 0 for k in fields))
                capacity = {k: caps[k] for k in fields}
                e.require(all(k in ("simulation", "buffered") for k in caps["layers"]))
                capacity["layers"] = caps["layers"]
            e.require(os_name in ("windows", "linux", "macos"))
        prefix = "Loopback" if loopback else "Pool"
        platform = "macOS" if os_name == "macos" else os_name.title()
        alias = f"{prefix} {index} · {platform} {len(labels)+1}"
        labels[row["alias"]] = alias
        initial = "enrolled" if row["info"] else "invited"
        state = "revoked" if row["revoked"] else row["activity"] or initial
        e.require(state in states)
        workers.append(dict(machine=alias, group=group, activity=state, capacity=capacity,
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
    # Use the coordinator clock and one acceptance per campaign. Polling,
    # downtime and retries between first dispatch and last result are included.
    starts = [r["time"] for r in log if r["state"] == "active"]
    accepted = [r for r in log if r["state"] == "accepted"]
    total = sum(t["total"] for t in tasks if t["state"] == "accepted")
    span = None
    if accepted and starts:
        span = (datetime.fromisoformat(accepted[-1]["time"]) -
                datetime.fromisoformat(starts[0])).total_seconds()
    pace = dict(completed=total, campaigns=len(accepted),
                per_hour=3600*total/span if span and span > 0 else None)
    return dict(loopback=loopback, workers=workers, tasks=tasks, leases=leases, log=log, pace=pace,
                ttl=int(options["ttl"]), remaining={k: float(v) for k, v in fleet.remaining(db).items()
                                                    if k in fleet.UNITS})
