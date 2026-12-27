"""One private append-only journal. Projections are disposable."""

from contextlib import closing, contextmanager
from datetime import datetime, timezone
import json
import re
import sqlite3
import tempfile
from pathlib import Path

from . import evidence as e, paired

MIB = 1024 * 1024
TERMINAL = ("accepted", "failed", "invalid", "interrupted", "cancelled", "expired")
STOPS = ("cancel", "exhausted", "finished")


def validate(config):
    if config["version"] == 4:
        from .endurance import definitions, diagnostic
        name = config["campaign"]
        if name.startswith("scale-"):
            from .scale_plan import definitions
        expected = diagnostic() if name == "file-protect" else definitions().get(name)
        e.require(expected and e.encode(config) == e.encode(expected), "workload")
        return
    if config["version"] == 3:
        from . import replica
        e.require(re.fullmatch("[a-z][a-z0-9-]{0,31}", config["campaign"]))
        if config["seeds"] == [replica.SUPPLEMENT]:
            expected = replica.supplement(0 if config["campaign"] == "extra-mixed-0" else 1)
        else:
            expected = replica.definition(config["campaign"], config["workload"],
                                          config["seeds"] != [replica.DEVELOPMENT])
        e.require(e.encode(config) == e.encode(expected), "workload")
        return
    study = config["version"] == 2
    buffered = config["layer"] == "buffered"
    e.require(set(config) == {"version", "campaign", "profile", "layer", "seeds",
                              "reference", "candidates", "limits"} |
              ({"workload"} if study else set()) |
              ({"pairs", "depths", "scan_limit_seconds"} if buffered else set()))
    e.require(type(config["version"]) is int and config["version"] in (1, 2))
    candidates = ["other-control", "direct", "scan-resistant"]
    if study:
        e.require(buffered and config["workload"] in paired.WORKLOADS)
        candidates += ["window-32", "resident-2q"]
    e.require(re.fullmatch("[a-z][a-z0-9-]{0,31}", config["campaign"]))
    e.require(config["profile"] in ("tiny", "small") and config["layer"] in ("simulation", "buffered"))
    if buffered:
        e.require(config["reference"] == "calibrate" and len(config["seeds"]) == 1
                  and config["candidates"] == candidates
                  and type(config["pairs"]) is int and 5 <= config["pairs"] <= 50
                  and type(config["scan_limit_seconds"]) is int and config["scan_limit_seconds"] > 0
                  and config["depths"] and len(set(config["depths"])) == len(config["depths"])
                  and all(type(d) is int and d in (1, 4, 16) for d in config["depths"]))
    else:
        e.require(config["reference"] == "lru" and config["candidates"] == list(e.CANDIDATES))
    seeds = config["seeds"]
    e.require(type(seeds) is list and 1 <= len(seeds) <= 1000 and
              all(type(s) is int and 0 <= s < 2**53 for s in seeds) and len(set(seeds)) == len(seeds))
    limits = config["limits"]
    e.require(set(limits) == {"seconds", "cpu_seconds", "memory_mib", "disk_mib",
                              "trials", "attempt_seconds", "retries"})
    e.require(all(type(v) is int and int(k != "retries") <= v <= 10**8
                  for k, v in limits.items()), "limits")


def connect(root):
    root.mkdir(parents=True, exist_ok=True)
    db = sqlite3.connect(root / "history.sqlite", timeout=10, isolation_level=None)
    db.executescript("""
        CREATE TABLE IF NOT EXISTS events (
            seq INTEGER PRIMARY KEY, version INTEGER NOT NULL DEFAULT 1,
            utc TEXT NOT NULL, campaign TEXT NOT NULL, job INTEGER, attempt INTEGER,
            state TEXT NOT NULL, payload TEXT NOT NULL
        );
        CREATE UNIQUE INDEX IF NOT EXISTS creation ON events(campaign) WHERE state='created';
        CREATE UNIQUE INDEX IF NOT EXISTS dispatch ON events(campaign, job, attempt)
            WHERE state='running';
        CREATE UNIQUE INDEX IF NOT EXISTS terminal ON events(campaign, job, attempt)
            WHERE state IN ('accepted','failed','invalid','interrupted','cancelled','expired');
        CREATE UNIQUE INDEX IF NOT EXISTS score ON events(campaign, job) WHERE state='accepted';
        CREATE TRIGGER IF NOT EXISTS immutable BEFORE UPDATE ON events
            BEGIN SELECT RAISE(ABORT, 'append only'); END;
        CREATE TRIGGER IF NOT EXISTS permanent BEFORE DELETE ON events
            BEGIN SELECT RAISE(ABORT, 'append only'); END;
    """)
    db.row_factory = sqlite3.Row
    return db


@contextmanager
def transaction(db):
    db.execute("BEGIN IMMEDIATE")
    with db:
        yield


@contextmanager
def review_copy(root):
    """Release the live journal before a potentially long offline replay."""
    uri = (root / "history.sqlite").resolve().as_uri() + "?mode=ro"
    with tempfile.TemporaryDirectory() as tmp:
        path = Path(tmp) / "history.sqlite"
        with closing(sqlite3.connect(uri, uri=True)) as live, closing(sqlite3.connect(path)) as copy:
            live.backup(copy, pages=256)
        yield path.parent


def busy(exc):
    # Python 3.10 lacks sqlite_errorcode and the symbolic result constants.
    return (getattr(exc, "sqlite_errorcode", None) in (5, 6)
            or str(exc) in ("database is locked", "database table is locked"))


@contextmanager
def single_worker(root):
    # Independent lock so controls and readers still work during a benchmark.
    lock = sqlite3.connect(root / "worker.lock", timeout=0)
    try:
        lock.execute("BEGIN EXCLUSIVE")
        yield
    finally:
        lock.close()


def append(db, name, state, job=None, attempt=None, **data):
    now = datetime.now(timezone.utc).isoformat(timespec="milliseconds")
    db.execute("INSERT INTO events(utc,campaign,job,attempt,state,payload) VALUES(?,?,?,?,?,?)",
               (now, name, job, attempt, state, e.encode(data)))


def create(db, config):
    validate(config)
    identity = e.identity()
    append(db, config["campaign"], "created", config=config, identity=identity, jobs=schedule(config))


def schedule(config):
    layer = "study:" + config["workload"] if "workload" in config else config["layer"]
    jobs = [dict(seed=s, inputs=e.input_hash(config["profile"], s, layer))
            for s in config["seeds"]]
    if config["layer"] == "buffered":
        jobs = list(paired.jobs(config, jobs[0]["inputs"]))
    return jobs


def events(db, name):
    return [dict(row) | {"payload": json.loads(row["payload"])} for row in db.execute(
        "SELECT * FROM events WHERE campaign=? ORDER BY seq", (name,))]


class History:
    def __init__(self, db, name):
        self.events = events(db, name)
        e.require(self.events and self.events[0]["state"] == "created", "unknown campaign")
        self.plan = self.events[0]["payload"]
        self.config = self.plan["config"]
        self.limits = self.config["limits"]
        self.jobs = self.plan["jobs"]
        self.latest = {}
        self.control = "created"
        self.trials = 0
        self.seconds = self.cpu = 0
        for row in self.events[1:]:
            if row["job"] is None:
                if row["state"] == "confirmation":
                    continue
                self.control = row["state"]
                continue
            self.latest[row["job"]] = row
            if row["state"] == "running":
                self.trials += 1
            if row["state"] in TERMINAL:
                self.seconds += row["payload"]["seconds"]
                self.cpu += row["payload"]["cpu"]

    def pending(self):
        if self.control == "cancel":
            return
        for i in range(len(self.jobs)):
            row = self.latest.get(i)
            if not row or (row["state"] not in ("running", "accepted", "cancelled")
                           and row["attempt"] <= self.limits["retries"]):
                yield i

    def request(self, i):
        job = self.jobs[i]
        req = dict(version=self.config["version"], campaign=self.config["campaign"], series=e.digest(self.plan),
                    profile=self.config["profile"], layer=self.config["layer"],
                    reference=self.config["reference"], candidates=self.config["candidates"],
                    job=i, attempt=self.latest.get(i, {}).get("attempt", 0) + 1, **job)
        return paired.bind(self, req) if req["layer"] == "buffered" else req

    def remaining(self):
        running = [r["payload"] for r in self.latest.values() if r["state"] == "running"]
        wall = sum(r["reserved"] for r in running)
        cpu = sum(r["reserved"] * r["lanes"] for r in running)
        return dict(seconds=max(0, self.limits["seconds"] - self.seconds - wall),
                    cpu_seconds=max(0, self.limits["cpu_seconds"] - self.cpu - cpu),
                    trials=max(0, self.limits["trials"] - self.trials))


def control(db, name, action):
    with transaction(db):
        history = History(db, name)
        e.require(history.control not in STOPS and action in ("pause", "resume", "cancel"),
                  "campaign stopped")
        append(db, name, action)


def finish(db, request, state, seconds, cpu, reason=None, scores=None, binding=None, **evidence):
    """Call inside a write transaction. A late submission cannot take over a retry."""
    name, job, attempt = (request[k] for k in ("campaign", "job", "attempt"))
    history = History(db, name)
    e.require(binding is None or binding == e.digest(request), "identity")
    row = history.latest.get(job)
    payload = dict(binding=e.digest(request), seconds=seconds, cpu=cpu, reason=reason, scores=scores or [], **evidence)
    e.require(row and row["attempt"] == attempt and state in TERMINAL, "late")
    if row["state"] != "running":
        e.require(row["state"] == state and row["payload"] == payload, "conflict")
        return
    e.require(row["payload"]["request"] == request, "identity")
    if history.control == "cancel":
        state = "cancelled"
        payload.update(reason="cancel", scores=[])
    e.require((state == "accepted") == bool(payload["scores"]), "invalid score")
    append(db, name, state, job, attempt, **payload)
