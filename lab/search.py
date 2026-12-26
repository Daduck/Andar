"""Foreground, resumable worker. A local journal never accepts remote jobs."""

import argparse
from contextlib import closing
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import shutil
import sqlite3
import time

from . import precision, agent, evidence as e, history, paired, runner, search_log as log, search_plan as plan, slot
from .history import MIB
from . import reuse_plan as reuse, reuse_check


def perform(directory, job, execute, sample):
    stage = job["stage"]
    if stage in reuse.CELLS:
        args = ["__reuse", job["candidate"], str(job["seed"]), stage]
        first = execute(args)
        e.require(first == execute(args), "replay")
        return json.loads(first)
    if stage in ("control", "screen"):
        args = ["__screen", "small", job["candidate"]]
        first = execute(args)
        e.require(first == execute(args), "replay")
        rows = json.loads(first)
        plan.validate_screen(job["candidate"], rows)
        return rows
    seed = str(job["seed"])
    if stage == "snapshot":
        folder = directory / "source"
        execute(["__prepare", folder, "small", seed, "--snapshot"])
        return dict(seed=job["seed"], attempt=int(directory.name),
                    sha256=e.file_hash([folder / "pages.andar"]))
    source = job["source"]
    folder = directory.parent / str(source["attempt"]) / "source"
    e.require(e.file_hash([folder / "pages.andar"]) == source["sha256"], "snapshot")
    if stage == "preflight":
        args = ["__preflight", folder, "small", seed, job["workload"], str(job["depth"])]
        allocation = json.loads(execute([*args, *job["names"]]))
        proof = {}
        if job.get("research"):
            key = job["workload"] + "/32768"
            proof["serial"] = {
                n: json.loads(execute(["__reuse", n, seed, "file", job["workload"]]))[key]
                for n in job["names"]}
            (directory / "proof.json").write_text(e.encode(dict(proof, allocation=allocation)),
                                                   encoding="ascii")
        else:
            base = allocation["lru"]
            e.require(set(allocation) == set(job["names"]) and 0 < 8192 * base[1] <= base[0] <= 32*MIB
                      and all(a == ([0, 0] if n == "direct" else base)
                              for n, a in allocation.items()), "allocation")
        raw = execute(["__inputs", "small", seed, "study:" + job["workload"]])
        inputs = hashlib.sha256(raw).hexdigest()
        e.require(e.file_hash([folder / "mixed.trace", folder / "mixed.oracle"]) == inputs, "inputs")
        return dict(inputs=inputs, allocation=allocation, **proof)
    _, proof = paired.run_pair(directory, job, execute, job, folder)
    for row in proof["members"].values():
        sample(row["peak_rss_bytes"] or 0)
        e.require((row["scan_seconds"] or 0) <= 10, "scan-limit")
    return proof["members"]


def window(journal, now):
    cfg = journal.cfg
    start, stop = cfg["hours"]
    after = max(now, journal.last_round + cfg["interval"])
    t = datetime.fromtimestamp(after, timezone.utc)
    remaining = agent.window((start, stop), t)
    # Do not begin work with less than one full reservation left in a window.
    if remaining < (181 if journal.protocol >= 2 else 61):
        after += (start * 3600 - (after % 86400)) % 86400
    return after


def reserve(db, j, root):
    cfg, job = j.cfg, j.pending
    stage = job["stage"]
    lanes = job.get("depth", 1) + 1  # Charge a helper as in the v1 worker.
    space = {"snapshot": 600, "overhead": 40, "preflight": 12}.get(stage, 1)
    cap = 60 if stage in ("snapshot", "preflight") else 15
    if "epochs" in job:
        cap = 180
    duration = min(cap,
                   cfg["seconds"] - j.used["seconds"],
                   (cfg["cpu_seconds"] - j.used["cpu_seconds"]) / lanes)
    if "arm" in job:
        duration = min(duration, cfg["arm_seconds"] - j.cost[log.arm_key(job)])
    reason = None
    journal_mib = (root / "history.sqlite").stat().st_size / MIB
    if j.used["trials"] >= cfg["trials"]:
        reason = "trials"
    elif duration <= j.planning:
        reason = "time-or-cpu"
    elif cfg["memory_mib"] < 64:
        reason = "memory"
    elif (cfg["disk_mib"] < j.used["disk_mib"] + journal_mib + space + 16
          or shutil.disk_usage(root).free < (space + 16) * MIB):
        reason = "disk"
    if reason:
        log.add(db, "exhausted", reason=reason)
        return
    j.used["trials"] += 1
    j.active = dict(job=job, duration=duration, lanes=lanes, space=space, attempt=j.used["trials"])
    if j.protocol == 3:
        j.active["planning"] = j.planning
    log.add(db, "reserved", **j.active)


def attempt(db, root, j, lock):
    r = j.active
    directory = root / "search" / str(r["attempt"])
    start = time.monotonic() - r.get("planning", 0)
    peak = 0

    def check():
        if time.monotonic() - start >= r["duration"]:
            raise runner.Stop("deadline")
        if peak > j.cfg["memory_mib"] * MIB:
            raise runner.Stop("memory")
        if runner.footprint(directory) > r["space"] * MIB:
            raise runner.Stop("disk")
        if lock and lock.poll() is not None:
            raise runner.Stop("worker-lost")
        if log.control(db) == "cancel":
            raise runner.Stop("cancel")

    def sample(value):
        nonlocal peak
        peak = max(peak, value)

    def execute(args, binding=None):
        return runner.watched(directory, j.identity, r, check, sample, args, True, binding)

    before = precision.busy_ticks() if j.protocol >= 2 else None
    state, reason, result = "accepted", None, None
    try:
        directory.mkdir(parents=True)
        job = r["job"]
        result = perform(directory, job, execute, sample)
        if job["stage"] == "screen":
            e.require(j.screens.get(job["candidate"], result) == result, "replay")
            plan.evaluate(result, j.screens)
        if j.protocol == 3:
            reuse_check.check(job, result)
        else:
            plan.verify_serial(job, result, j.screens)
        check()
    except KeyboardInterrupt:
        state, reason = "interrupted", "keyboard"
    except (runner.Stop, e.Invalid) as exc:
        reason = str(exc)
        state = "interrupted" if reason == "cancel" else "failed"
    except OSError as exc:
        state, reason = "failed", "disk" if exc.errno == 28 else "execution"
    except (KeyError, ValueError, TypeError, IndexError):
        state, reason = "failed", "schema"
    elapsed = time.monotonic() - start
    data = dict(seconds=elapsed, cpu_seconds=elapsed * r["lanes"], peak=peak / MIB,
                disk=runner.footprint(directory) / MIB, result=result if state == 'accepted' else None, reason=reason)
    if before:
        data["busy"] = precision.load_between(before, precision.busy_ticks())
    with history.transaction(db):
        log.add(db, state, **data)
        if reason == "keyboard" and log.control(db) != "cancel":
            log.add(db, "pause")
    j.finish(state, data, db.execute("SELECT utc FROM search WHERE state=? ORDER BY seq DESC LIMIT 1",
                                     (state,)).fetchone()[0])
    print(r["attempt"], r["job"]["stage"], r["job"].get("candidate", ""), state,
          reason or "", flush=True)


def run(db, root):
    with history.single_worker(root):
        with history.transaction(db):
            j = log.recover(db, log.Journal(db))
        if log.control(db) in (*log.STOP, "pause"):
            return
        with slot.exclusive():
            e.require(j.identity == e.identity(), "different build or machine")
        while log.control(db) not in (*log.STOP, "pause"):
            now = int(time.time())
            if j.pending and window(j, now) > now:
                time.sleep(1)
                continue
            with slot.exclusive() as lock:
                while True:
                    with history.transaction(db):
                        if log.control(db) in (*log.STOP, "pause"):
                            return
                        if j.pending is None:
                            log.add(db, "finished")
                            return
                        now = int(time.time())
                        if window(j, now) > now:
                            break
                        reserve(db, j, root)
                    if not j.active:
                        return
                    attempt(db, root, j, lock)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=e.ROOT / "runs/search")
    cmds = parser.add_subparsers(dest="action", required=True)
    init = cmds.add_parser("init")
    init.add_argument("preset", choices=log.PRESETS)
    init.add_argument("--hours", nargs=2, type=int, metavar=("START", "STOP"))
    for name in (*log.FIELDS, "arm_seconds", "memory_mib", "interval", "patience"):
        init.add_argument("--" + name.replace("_", "-"), type=int)
    for action in ("run", "pause", "resume", "cancel", "status", "verify"):
        cmds.add_parser(action)
    opts = vars(parser.parse_args())
    action, root = opts.pop("action"), opts.pop("root")
    try:
        with closing(history.connect(root)) as db:
            if action == "init":
                with slot.exclusive():
                    log.create(db, log.config(**opts), e.identity())
            elif not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='search'").fetchone():
                raise e.Invalid("initialize the search root first")
            elif action == "verify":
                from .search_verify import verify
                with history.single_worker(root), slot.exclusive():
                    verify(db, root)
            elif action in ("pause", "resume", "cancel"):
                log.change(db, action)
                if action == "cancel":
                    try:
                        with history.single_worker(root), history.transaction(db):
                            log.recover(db, log.Journal(db))
                    except sqlite3.OperationalError as exc:
                        if "locked" not in str(exc):
                            raise
            if action in ("run", "resume"):
                run(db, root)
            print(e.encode(log.Journal(db).summary()))
    except (ValueError, sqlite3.Error, OSError) as exc:
        parser.error(str(exc))


if __name__ == "__main__":
    main()
