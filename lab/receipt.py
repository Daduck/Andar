"""Reconstruct the only legal E1 requests from a pinned lease before committing scores."""

import json
import os
import re
import subprocess
import tempfile
from pathlib import Path

from . import evidence as e, endurance, history as h, paired, public, replica


def revision(identity):
    build = identity["build"]
    e.require(build["dirty"] is False and build["profile"] == "release"
              and build["os"] in ("linux", "windows", "macos")
              and re.fullmatch("[0-9a-f]{64}", build["binary_sha256"]), "build")
    return e.digest([build["commit"], build["lock"], identity["evaluator"]])


def prepare(config):
    h.validate(config)
    identity = e.identity()
    jobs = h.schedule(config)
    e.require(len(jobs) <= (230 if config["version"] == 4 else 200) and config["limits"]["trials"] <= 250)
    expected = []
    if config["layer"] == "buffered":
        profile, seed = config["profile"], str(config["seeds"][0])
        with tempfile.TemporaryDirectory() as tmp:
            directory = Path(tmp) / "snapshot"
            subprocess.run([e.BENCH, "__prepare", directory, profile, seed, "--snapshot"],
                           timeout=120, check=True)
            expected = dict(snapshot=e.file_hash([directory / "pages.andar"]))
        if config["version"] in (3, 4):
            policies = endurance.POLICIES if config["version"] == 4 else replica.POLICIES
            expected["serial"] = {k: replica.prediction(k, seed, config["workload"])
                                  for k in policies}
        else:
            replay = subprocess.check_output([e.BENCH, "__simulate", profile, seed,
                                              config.get("workload", "mixed"),
                                              "256" if profile == "tiny" else "32768"], timeout=30)
            expected["serial"] = {r["policy"]: r for r in json.loads(replay)["original"]}
    else:
        for job in jobs:
            req = dict(**job, profile=config["profile"], layer="simulation", reference="lru")

            def execute(args, verify=False):
                return subprocess.check_output([e.BENCH, *args], timeout=120,
                                               env=dict(os.environ, ANDAR_JOB=e.digest(req)))

            with tempfile.TemporaryDirectory() as tmp:
                expected.append(e.simulation(Path(tmp) / "run", req, identity["build"], execute))
    return dict(config=config, jobs=jobs, expected=expected, revision=revision(identity))


def pack(history, size):
    e.require(history.control in h.STOPS)
    rows = [dict(job=r["job"], attempt=r["attempt"], state=r["state"], data=r["payload"])
            for r in history.events if r["state"] in h.TERMINAL]
    return dict(series=e.digest(history.plan), rows=rows, size=size, state=history.control)


def allocation(source, cfg, predictions=None):
    e.require(set(source) == {"attempt", "allocation", "sha256"}
              and re.fullmatch("[a-f0-9]{64}", source["sha256"]))
    by_name = source["allocation"]
    if cfg["version"] in (3, 4):
        # Fixed struct overhead may vary. Each policy must pay its exact
        # incremental cost and preserve the predicted effective capacity.
        policies = endurance.POLICIES if cfg["version"] == 4 else replica.POLICIES
        e.require(set(by_name) == set(policies) and by_name["direct"] == [0, 0])
        offset = by_name["lru"][0] - predictions["lru"]["cache_bytes"]
        for name in policies:
            size, slots = by_name[name]
            expected = predictions[name]
            e.require(type(size) is type(slots) is int and slots == expected["slots"]
                      and 0 <= size <= 32 * h.MIB
                      and size == expected["cache_bytes"] + (offset if slots else 0)
                      and (not slots or 32 * h.MIB - size < 8241), "allocation")
        return
    names = paired.STUDY if cfg["version"] == 2 else paired.POLICIES
    e.require(set(by_name) == set(names) and by_name["direct"] == [0, 0])
    size, slots = by_name["lru"]
    budget = (4096 if cfg["profile"] == "small" else 32) * 8192
    e.require(type(slots) is type(size) is int and 0 < slots * 8192 < size <= budget
              and budget - size < 16384
              and all(by_name[k] == [size, slots] for k in names if k != "direct"), "allocation")


def evaluate(db, spec, identity, proof):
    """Call in a savepoint. Roll back the entire import on any bad member."""
    cfg = spec["config"]
    name, limits = cfg["campaign"], cfg["limits"]
    e.require(set(proof) == {"series", "state", "size", "rows"} and proof["state"] in h.STOPS
              and type(proof["size"]) is int and 0 < proof["size"] <= limits["disk_mib"] * h.MIB
              and 0 < len(proof["rows"]) <= limits["trials"] and revision(identity) == spec["revision"])
    if cfg["version"] == 4:
        e.require(proof["size"] <= 64 * h.MIB, "retained disk")
    h.append(db, name, "created", config=cfg, identity=identity, jobs=spec["jobs"])
    local = h.History(db, name)
    e.require(e.digest(local.plan) == proof["series"], "identity")
    for record in proof["rows"]:
        e.require(set(record) == {"job", "attempt", "state", "data"})
        job, state, data = record["job"], record["state"], record["data"]
        e.require(type(job) is int and job == next(local.pending(), None) and state in h.TERMINAL)
        fields = {"binding", "seconds", "cpu", "reason", "scores", "peak"}
        extras = {"source", "members"}
        if cfg["version"] in (3, 4):
            extras.add("context")
        e.require(set(data) in (fields, fields | extras))
        req = local.request(job)
        attempt = req["attempt"]
        e.require(record["attempt"] == attempt and data["binding"] == e.digest(req), "identity")
        lanes = 17 if cfg["layer"] == "buffered" and not job else req.get("depth", 1) + 1
        elapsed = public.number(data["seconds"])
        e.require(elapsed > 0 and data["cpu"] == elapsed * lanes
                  and (state != "accepted" or elapsed <= limits["attempt_seconds"] + .1))
        if state == "accepted":
            e.require(data["reason"] is None and data["scores"]
                      and 0 <= public.number(data["peak"]) <= limits["memory_mib"] * h.MIB)
            if cfg["layer"] == "simulation":
                e.require(data["scores"] == spec["expected"][job], "replay")
            else:
                e.require(data["source"]["sha256"] == spec["expected"]["snapshot"], "snapshot")
                allocation(data["source"], cfg, spec["expected"]["serial"])
                e.require(data["source"] == req["source"] if job else data["source"]["attempt"] == attempt)
                e.require(set(data["members"]) == {"reference", "candidate"})
                for member in data["members"].values():
                    e.require((member["peak_rss_bytes"] or 0) <= data["peak"])
                    expected = spec["expected"]["serial"][member["policy"]]
                    if req["depth"] == 1 and member["slots"] == expected["slots"]:
                        epochs = req.get("epochs", 1)
                        e.require(member["A"]["file_reads"] == expected["a_misses"] * epochs
                                  and member["B"]["file_reads"] == expected["b_misses"] * epochs, "replay")
            list(public.scores(req, data))
        else:
            e.require(not data["scores"] and data["reason"] in public.REASONS)
        h.append(db, name, "running", job, attempt, request=req, lanes=lanes, reserved=elapsed)
        h.append(db, name, state, job, attempt, **data)
        local.latest[job] = dict(state=state, attempt=attempt, payload=data)
    local = h.History(db, name)
    e.require(local.seconds <= limits["seconds"] and local.cpu <= limits["cpu_seconds"]
              and proof["state"] == "finished" and len(local.latest) == len(local.jobs)
              and all(r["state"] == "accepted" for r in local.latest.values()), "incomplete")
    h.append(db, name, "finished", size=proof["size"])
    public.project(h.History(db, name), "review")
    return local
