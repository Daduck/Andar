"""Single-writer lease state. All transitions run under BEGIN IMMEDIATE."""

import json
import re
import secrets
import time

from . import evidence as e, history as h, receipt

UNITS = ("seconds", "cpu_seconds", "trials", "disk_mib")


def connect(root):
    db = h.connect(root)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS pool(id INTEGER PRIMARY KEY CHECK(id=1), settings TEXT);
        CREATE TABLE IF NOT EXISTS workers(
          alias TEXT PRIMARY KEY, physical TEXT NOT NULL, invite TEXT, token TEXT,
          revoked INTEGER DEFAULT 0, info TEXT, seen REAL, activity TEXT);
        CREATE TABLE IF NOT EXISTS tasks(
          name TEXT PRIMARY KEY, spec TEXT, target TEXT, retries INTEGER, state TEXT);
        CREATE TABLE IF NOT EXISTS leases(
          name TEXT, gen INTEGER, alias TEXT, physical TEXT, started REAL, expires REAL,
          fence REAL, state TEXT, cost TEXT, receipt TEXT, progress INTEGER DEFAULT 0,
          PRIMARY KEY(name,gen));
        CREATE UNIQUE INDEX IF NOT EXISTS one_live ON leases(name) WHERE state='active';
        CREATE UNIQUE INDEX IF NOT EXISTS one_group ON leases(physical) WHERE state='active';
        CREATE UNIQUE INDEX IF NOT EXISTS one_score ON leases(name) WHERE state='accepted';
        CREATE TABLE IF NOT EXISTS ledger(
          seq INTEGER PRIMARY KEY, at REAL, name TEXT, gen INTEGER, alias TEXT, state TEXT, digest TEXT);
    """)
    return db


def event(db, state, name=None, gen=None, alias=None, digest=None):
    db.execute("INSERT INTO ledger VALUES(NULL,?,?,?,?,?,?)", (time.time(), name, gen, alias, state, digest))


def settings(db):
    row = db.execute("SELECT settings FROM pool").fetchone()
    e.require(row, "initialize pool first")
    return json.loads(row[0])


def label(name):
    e.require(re.fullmatch("[a-z][a-z0-9-]{0,31}", name), "invalid alias")
    return name


def invite(db, alias, group):
    code = secrets.token_urlsafe(32)
    approve(db, alias, group, e.digest(code))
    return code


def approve(db, alias, group, request):
    e.require(re.fullmatch("[0-9a-f]{64}", request), "invalid enrollment fingerprint")
    e.require(not db.execute("SELECT 1 FROM workers WHERE invite=?", (request,)).fetchone(),
              "request already pending")
    db.execute("INSERT INTO workers(alias,physical,invite) VALUES(?,?,?)",
               (label(alias), label(group), request))
    event(db, "invited", alias=alias)


def queue(db, spec, target=None, retries=1, held=False):
    cfg = spec["config"]
    e.require(0 <= retries <= 5 and spec["revision"] == settings(db)["revision"])
    e.require(not h.events(db, cfg["campaign"]))
    state = "held" if held else "queued"
    db.execute("INSERT INTO tasks VALUES(?,?,?,?,?)",
               (cfg["campaign"], e.encode(spec), label(target) if target else None, retries, state))
    event(db, state, cfg["campaign"])


def remaining(db, group=None):
    if group is None:
        allowance = settings(db)["budget"]
        rows = db.execute("SELECT cost FROM leases")
    else:
        allowance = settings(db)["group_budget"]
        rows = db.execute("SELECT cost FROM leases WHERE physical=?", (group,))
    for row in rows:
        for key, n in json.loads(row[0]).items():
            allowance[key] -= n
    return allowance


def close(db, row, state, digest=None, local=None):
    name, gen = row["name"], row["gen"]
    cost = json.loads(row["cost"])
    if local:
        cost.update(seconds=local.seconds, cpu_seconds=local.cpu, trials=local.trials)
        if local.config["version"] == 4:
            # One regenerable page fixture was released before the receipt.
            cost["disk_mib"] = 64
    db.execute("""UPDATE leases SET state=?,receipt=?,cost=?,
                  fence=CASE WHEN ? IS NULL THEN fence ELSE 0 END WHERE name=? AND gen=?""",
               (state, digest, e.encode(cost), digest, name, gen))
    retries = db.execute("SELECT retries FROM tasks WHERE name=?", (name,)).fetchone()[0]
    task = state if state in ("accepted", "cancelled") or gen > retries else "queued"
    db.execute("UPDATE tasks SET state=? WHERE name=?", (task, name))
    event(db, state, name, gen, row["alias"], digest)


def expire(db, now):
    for row in db.execute("SELECT * FROM leases WHERE state='active' AND expires<=?", (now,)).fetchall():
        close(db, row, "expired")


def control(db, action, name):
    if action == "revoke":
        e.require(db.execute("UPDATE workers SET revoked=1,invite=NULL,token=NULL WHERE alias=?",
                             (name,)).rowcount, "unknown worker")
        for row in db.execute("SELECT * FROM leases WHERE alias=? AND state='active'", (name,)).fetchall():
            close(db, row, "revoked")
        event(db, action, alias=name)
        return
    if action == "cancel":
        row = db.execute("SELECT * FROM leases WHERE name=? AND state='active'", (name,)).fetchone()
        if row:
            close(db, row, "cancelled")
            return
    before, after = {"pause": ("queued", "paused"), "resume": ("paused", "queued"),
                     "release": ("held", "queued"), "cancel": ("queued", "cancelled")}[action]
    e.require(db.execute("UPDATE tasks SET state=? WHERE name=? AND (state=? OR (state IN ('paused','held') AND ?='cancel'))",
                         (after, name, before, action)).rowcount, "invalid state")
    event(db, after, name)


def fits(config, caps):
    limits = config["limits"]
    lanes = 17 if config["layer"] == "buffered" else 2
    return (e.digest(config) in caps["allowed"] and config["layer"] in caps["layers"]
            and caps["lanes"] >= lanes and all(limits[k] <= caps[k] for k in (*UNITS, "memory_mib")))


def claim(db, worker, msg, now, options):
    info = json.loads(worker["info"])
    alias, group = worker["alias"], worker["physical"]
    if db.execute("SELECT 1 FROM leases WHERE physical=? AND fence>?", (group, now)).fetchone():
        return dict(status="fenced")
    left = remaining(db)
    if "group_budget" in options:
        local = remaining(db, group)
        left = {k: min(left[k], local[k]) for k in UNITS}
        if options.get("finished") or db.execute(
                "SELECT 1 FROM tasks WHERE state IN ('expired','invalid','failed','revoked','cancelled')"
        ).fetchone():
            return dict(status="stop")
    if options.get("scale") and options.get("arm"):
        from .scale_plan import HOSTS
        if alias not in HOSTS[:options["arm"]]:
            return dict(status="stop")
    idle = "idle"
    for task in db.execute("SELECT * FROM tasks WHERE state='queued' ORDER BY rowid"):
        spec = json.loads(task["spec"])
        cfg, name = spec["config"], task["name"]
        gen = db.execute("SELECT count(*)+1 FROM leases WHERE name=?", (name,)).fetchone()[0]
        if options.get("scale"):
            from .scale_plan import eligible
            if not eligible(options, name, alias, gen, now):
                continue
        elif "group_budget" in options and cfg.get("purpose") == "probe":
            from .endurance import WINDOW
            if "started" not in options or now >= options["started"] + WINDOW:
                continue
        platform = spec.get("platform", {})
        if (task["target"] not in (alias, None) or not fits(cfg, info["caps"])
                or any(info["identity"]["build"][k] != v for k, v in platform.items())):
            idle = "incompatible"
            continue
        cost = {k: cfg["limits"][k] for k in UNITS}
        if any(cost[k] > left[k] for k in UNITS):
            idle = "budget"
            continue
        if cost["disk_mib"] > msg["free"] or cost["seconds"] + 15 > msg["window"]:
            idle = "local-limit"
            continue
        fence = now + cost["seconds"] + 15
        ttl = options["ttl"]
        db.execute("INSERT INTO leases VALUES(?,?,?,?,?,?,?,'active',?,NULL,0)",
                   (name, gen, alias, group, now, min(now + ttl, fence), fence, e.encode(cost)))
        db.execute("UPDATE tasks SET state='active' WHERE name=?", (name,))
        event(db, "active", name, gen, alias)
        return dict(status="active", name=name, gen=gen, config=cfg, ttl=ttl,
                    series=e.digest(dict(config=cfg, identity=info["identity"], jobs=spec["jobs"])))
    return dict(status=idle)


def submit(db, row, msg):
    name, gen = row["name"], row["gen"]
    proof = msg["proof"]
    digest = e.digest(proof)
    if row["state"] != "active":
        status = "late" if not row["receipt"] else "duplicate" if row["receipt"] == digest else "conflict"
        event(db, status, name, gen, row["alias"], digest)
        return dict(status=status, counted=status == "duplicate" and row["state"] == "accepted")
    spec = json.loads(db.execute("SELECT spec FROM tasks WHERE name=?", (name,)).fetchone()[0])
    info = json.loads(db.execute("SELECT info FROM workers WHERE alias=?", (row["alias"],)).fetchone()[0])
    db.execute("SAVEPOINT verify_result")
    local = None
    try:
        local = receipt.evaluate(db, spec, info["identity"], proof)
        state = "accepted"
    except (ValueError, KeyError, TypeError, IndexError, OverflowError):
        db.execute("ROLLBACK TO verify_result")
        state = "failed" if proof.get("state") in ("cancel", "exhausted", "lost") else "invalid"
    db.execute("RELEASE verify_result")
    close(db, row, state, digest, local)
    return dict(status=state, counted=state == "accepted")


def exchange(db, msg, now=None):
    now = time.time() if now is None else now
    options = settings(db)
    worker = db.execute("SELECT * FROM workers WHERE alias=?", (msg["alias"],)).fetchone()
    e.require(worker and not worker["revoked"], "denied")
    op, token = msg["op"], e.digest(msg["token"])
    if op == "enroll":
        info = msg["info"]
        e.require(worker["invite"] == e.digest(msg["code"]) and len(msg["token"]) >= 40
                  and receipt.revision(info["identity"]) == options["revision"], "denied")
        db.execute("UPDATE workers SET invite=NULL,token=?,info=? WHERE alias=?",
                   (token, e.encode(info), worker["alias"]))
        event(db, "enrolled", alias=worker["alias"])
        return dict(status="enrolled")
    e.require(worker["token"] and secrets.compare_digest(worker["token"], token), "denied")
    expire(db, now)
    if op == "claim":
        result = claim(db, worker, msg, now, options)
    elif op == "idle":
        result = dict(status="paused")
    else:
        row = db.execute("SELECT * FROM leases WHERE alias=? AND name=? AND gen=?",
                         (worker["alias"], msg["name"], msg["gen"])).fetchone()
        e.require(row and op in ("beat", "submit"), "denied")
        if op == "submit":
            result = submit(db, row, msg)
        elif row["state"] == "active":
            e.require(type(msg["progress"]) is int and 0 <= msg["progress"] <= 250)
            db.execute("UPDATE leases SET expires=min(fence,?),progress=? WHERE name=? AND gen=?",
                       (now + options["ttl"], msg["progress"], row["name"], row["gen"]))
            result = dict(status="active")
        else:
            result = dict(status="stop")
    if "group_budget" in options:
        db.execute("INSERT INTO contacts VALUES(?,?,?)", (now, worker["alias"], result["status"]))
    db.execute("UPDATE workers SET seen=?,activity=? WHERE alias=?", (now, result["status"], worker["alias"]))
    return result
