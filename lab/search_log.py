"""One append-only local experiment per coordinator root."""

from collections import Counter
import json
import time
from . import evidence as e, history, reuse_check, reuse_plan as reuse, search_plan as plan

STOP = ("cancel", "failed", "finished", "exhausted")
RESEARCH = {
    "explore": (4, 5, 600, 1200, 40, 256),
    "hour": (12, 5, 3600, 61200, 2000, 5120),
    "overnight": (24, 5, 28800, 489600, 6000, 8192),
    "weekend": (48, 9, 172800, 2937600, 24000, 12288),
}
PRESETS = {
    **RESEARCH,
    # rounds, pairs, occupied seconds, lane seconds, attempts, disk MiB
    "precision": (1, 5, 7200, 122400, 500, 2048),
    "check": (4, 5, 180, 600, 24, 128),
    "series": (6, 5, 3600, 60000, 1200, 5120),
    "night": (10, 15, 28800, 460800, 3600, 8192),
    "continuous": (12, 101, 172800, 2764800, 21000, 16384),
}
FIELDS = ("rounds", "pairs", "seconds", "cpu_seconds", "trials", "disk_mib")


def config(preset, **settings):
    cfg = dict(zip(FIELDS, PRESETS[preset]), preset=preset, memory_mib=1024, arm_seconds=120,
               hours=[0, 24], interval=0, patience=5)
    if preset in RESEARCH:
        cfg.update(arm_seconds=900, patience=48)
    cfg.update({k: v for k, v in settings.items() if v is not None})
    start, stop = cfg["hours"]
    if preset in RESEARCH:
        e.require(2 <= cfg["rounds"] <= len(reuse.SPACE) and cfg["rounds"] % 2 == 0, "rounds")
    else:
        e.require(cfg["rounds"] <= len(plan.SPACE), "rounds")
    e.require(0 <= start < 24 and 0 <= stop <= 24 and start != stop and
              0 <= cfg["interval"] <= 86400 and 1 <= cfg["rounds"]
              and 5 <= cfg["pairs"] <= 501 and all(0 < cfg[k] <= 10**8 for k in
              (*FIELDS, "memory_mib", "arm_seconds", "patience")), "limits")
    return cfg


def add(db, state, **data):
    db.execute("INSERT INTO search(utc,state,data) VALUES(?,?,?)",
               (int(time.time()), state, e.encode(data)))


def protocol(preset):
    return 3 if preset in RESEARCH else 2 if preset == "precision" else 1


def create(db, cfg, identity):
    with history.transaction(db):
        db.execute("CREATE TABLE search(seq INTEGER PRIMARY KEY,utc INTEGER NOT NULL,"
                   "state TEXT NOT NULL,data TEXT NOT NULL)")
        db.execute("CREATE INDEX search_controls ON search(seq) WHERE state NOT IN "
                   "('reserved','accepted','interrupted')")
        for op in ("UPDATE", "DELETE"):
            db.execute(f"CREATE TRIGGER search_{op} BEFORE {op} ON search "
                       "BEGIN SELECT RAISE(ABORT,'append only'); END")
        add(db, "ready", config=cfg, identity=identity, protocol=protocol(cfg["preset"]))


def control(db):
    return db.execute("SELECT state FROM search WHERE state NOT IN "
                      "('reserved','accepted','interrupted') ORDER BY seq DESC LIMIT 1").fetchone()[0]


def change(db, action):
    with history.transaction(db):
        state = control(db)
        e.require(state not in STOP and (action != "resume" or state == "pause"), "state")
        add(db, action)


class Journal:
    def __init__(self, db):
        self.used = Counter()
        self.cost = Counter()
        self.results = []
        self.screens = {}
        self.accepted_ids = []
        self.load = {}
        self.planning = 0
        self.overhead = {}
        self.charges = []
        self.losses = []
        self.active = None
        self.last_round = 0
        self.reason = None
        for seq, utc, state, raw in db.execute("SELECT * FROM search ORDER BY seq"):
            data = json.loads(raw)
            e.require(state in (*STOP, "ready", "pause", "resume", "reserved", "accepted",
                                "interrupted"), "state")
            if seq == 1:
                e.require(state == "ready" and data["protocol"] in (1, 2, 3))
                self.cfg, self.identity = data["config"], data["identity"]
                from . import precision
                self.protocol = data["protocol"]
                e.require(self.protocol == protocol(self.cfg["preset"]))
                if self.protocol == 3:
                    self.flow = reuse.schedule(self.cfg)
                else:
                    self.flow = precision.schedule() if self.protocol == 2 else plan.schedule(self.cfg)
                self.pending = next(self.flow)
            if state == "reserved":
                e.require(not self.active and data["job"] == self.pending and
                          data["attempt"] == self.used["trials"] + 1, "dispatch")
                self.active = data
                self.used["trials"] += 1
            elif state in ("accepted", "interrupted", "failed"):
                self.finish(state, data, utc)
            if state not in ("reserved", "accepted", "interrupted"):
                self.state, self.reason = state, data.get("reason")

        e.require(self.state != "finished" or (not self.active and self.pending is None), "incomplete")

    def finish(self, state, data, utc):
        e.require(self.active is not None, "dispatch")
        job = self.active["job"]
        seconds = data["seconds"]
        e.require(0 <= seconds and data["cpu_seconds"] == seconds * self.active["lanes"]
                  and data["peak"] >= 0 and data["disk"] >= 0, "accounting")
        attempt = self.active["attempt"]
        if self.protocol == 3:
            overhead = self.active["planning"]
            e.require(0 <= overhead <= seconds)
            self.overhead[attempt] = overhead
            self.charges.append((attempt, job, seconds, state))
            self.planning = 0
        if state == "accepted":
            self.accepted_ids.append(self.active["attempt"])
            load = data.get("busy")
            e.require(load is None or (type(load) in (float, int) and 0 <= load <= 100))
            self.load[self.active["attempt"]] = load
        self.active = None
        self.used.update(seconds=seconds, cpu_seconds=data["cpu_seconds"], disk_mib=data["disk"])
        self.used["memory_mib"] = max(self.used["memory_mib"], data["peak"])
        if "arm" in job:
            self.cost[arm_key(job)] += seconds
        if state != "accepted":
            self.losses.append((job, data["reason"], seconds))
            return
        result = data["result"]
        if self.protocol == 3:
            reuse_check.check(job, result)
        elif job["stage"] in ("control", "screen"):
            candidate = job["candidate"]
            plan.validate_screen(candidate, result)
            e.require(self.screens.setdefault(candidate, result) == result, "replay")
        else:
            plan.verify_serial(job, result, self.screens)
        self.results.append((job, result, seconds, utc))
        start = time.perf_counter()
        try:
            self.pending = self.flow.send(result)
        except StopIteration:
            self.pending = None
        if self.pending and "arm" in self.pending and self.protocol == 3:
            self.planning = time.perf_counter() - start
        if (job["stage"] in ("screen", "quick", "extend") and self.pending and
                self.pending.get("round", 0) > job["round"]):
            self.last_round = utc

    def summary(self):
        return dict(state=self.state, reason=self.reason, accepted=len(self.results),
                    losses=len(self.losses), spent=dict(self.used), arm_seconds=dict(self.cost),
                    pending=self.pending and self.pending["stage"])


def arm_key(job):
    return f'{job["arm"]}-{job["search_seed"]}' if "search_seed" in job else job["arm"]


def recover(db, journal):
    if journal.active:
        r = journal.active
        add(db, "interrupted", seconds=r["duration"], cpu_seconds=r["duration"] * r["lanes"],
            disk=r["space"], peak=0, reason="worker-lost")
        return Journal(db)
    return journal
