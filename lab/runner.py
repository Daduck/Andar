"""One foreground worker with durable reservations, cancellation and bounded retries."""

import os
import shutil
import subprocess
import sys
import time

from . import evidence as e, paired
from .history import (History, MIB, STOPS, append, finish, single_worker, transaction)


def footprint(path):
    return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())


def darwin_resident(pid):
    """proc_info.h PROC_PIDTASKINFO. Sample current RSS between peak checks."""
    import ctypes as c
    library = c.CDLL("/usr/lib/libproc.dylib")
    task = (c.c_uint64 * 12)()
    n = library.proc_pidinfo(pid, 4, c.c_uint64(0), c.byref(task), c.sizeof(task))
    return task[1] if n == c.sizeof(task) else 0


def peak_bytes(proc):
    if sys.platform == "win32":
        import ctypes as c

        class Counters(c.Structure):
            _fields_ = [("size", c.c_uint32), ("faults", c.c_uint32),
                        ("peak", c.c_size_t), ("rest", c.c_size_t * 7)]
        mem = Counters()
        if c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(int(proc._handle)),
                                               c.byref(mem), c.sizeof(mem)):
            return mem.peak
    elif sys.platform == "darwin":
        resident = darwin_resident(proc.pid)
        if resident > 0:
            return resident
    elif sys.platform.startswith("linux"):
        try:
            with open(f"/proc/{proc.pid}/status") as stream:
                for line in stream:
                    if line.startswith("VmHWM:"):
                        return int(line.split()[1]) * 1024
        except (ProcessLookupError, FileNotFoundError):
            pass
    # Linux can release the address space (and VmHWM) just before waitpid
    # reports exit. Never ignore a missing sample from a still-running child.
    try:
        proc.wait(timeout=0.05)
    except subprocess.TimeoutExpired as exc:
        raise e.Invalid("memory-probe") from exc
    return 0


class Stop(Exception):
    pass


def reserve(db, root, name):
    """No executable is launched until the caller commits this reservation."""
    h = History(db, name)
    if h.control in (*STOPS, "pause"):
        return None
    i = next(h.pending(), None)
    if i is None:
        append(db, name, "finished")
        return None
    remaining = h.remaining()
    try:
        req = h.request(i)
    except e.Invalid as exc:
        append(db, name, "exhausted", reason=str(exc))
        return None
    # Charge all benchmark lanes plus a helper for the full elapsed time.
    prepare = req["layer"] == "buffered" and not i
    lanes = 17 if prepare else req.get("depth", 1) + 1
    duration = min(h.limits["attempt_seconds"], remaining["seconds"],
                   remaining["cpu_seconds"] / lanes)
    disk = min(h.limits["disk_mib"] * MIB - footprint(root / name),
               shutil.disk_usage(root).free - 16 * MIB)
    reason = None
    if remaining["trials"] == 0:
        reason = "trials"
    elif duration <= 0:
        reason = "time" if remaining["seconds"] <= 0 else "cpu"
    elif disk < (600 if prepare and req["profile"] == "small" else 64) * MIB:
        reason = "disk"
    elif h.limits["memory_mib"] < 64:
        reason = "memory"
    if reason:
        append(db, name, "exhausted", reason=reason)
        return None
    append(db, name, "running", i, req["attempt"], request=req, reserved=duration,
           lanes=lanes, disk=disk)
    return req, duration, lanes, disk


def recover(db, name):
    # We hold the process lock. A lost attempt consumes its entire reservation.
    for row in History(db, name).latest.values():
        if row["state"] == "running":
            p = row["payload"]
            finish(db, p["request"], "interrupted", p["reserved"],
                   p["reserved"] * p["lanes"], "worker-lost")


def watched(directory, identity, request, check, sample, args, verify=False, binding=None):
    check()
    e.require(e.file_hash([e.BENCH]) == identity["build"]["binary_sha256"], "build")
    env = dict(os.environ, ANDAR_JOB=binding or e.digest(request), ANDAR_WATCH_WORKER="1")
    # Redirect instead of polling a pipe that could fill before the child exits.
    with (directory / "stderr.log").open("ab") as log, (directory / "output").open("w+b") as output:
        with subprocess.Popen([e.BENCH, *args], stdin=subprocess.PIPE, stdout=output,
                              stderr=log, env=env) as proc:
            try:
                while True:
                    sample(peak_bytes(proc))
                    check()
                    try:
                        code = proc.wait(timeout=0.05)
                        break
                    except subprocess.TimeoutExpired:
                        continue
            finally:
                if proc.poll() is None:
                    proc.kill()
            check()
            if code:
                if verify:
                    raise e.Invalid("verification")
                raise OSError("benchmark failed")
            output.seek(0)
            return output.read()


def attempt(db, root, plan, reservation, deadline=None):
    request, duration, lanes, disk = reservation
    name = request["campaign"]
    directory = root / name / f'{request["job"]}-{request["attempt"]}'
    limits = plan["config"]["limits"]
    start = time.monotonic()
    peak = 0

    def check():
        if time.monotonic() - start >= duration or (deadline and time.monotonic() >= deadline):
            raise Stop("deadline")
        if peak > limits["memory_mib"] * MIB:
            raise Stop("memory")
        if footprint(directory) > disk:
            raise Stop("disk")
        state = db.execute("SELECT state FROM events WHERE campaign=? AND job IS NULL "
                           "ORDER BY seq DESC LIMIT 1", (name,)).fetchone()[0]
        if state == "cancel":
            raise Stop("cancel")

    def sample(value):
        nonlocal peak
        peak = max(peak, value)

    def execute(args, verify=False, binding=None):
        return watched(directory, plan["identity"], request, check, sample, args, verify, binding)

    state, reason, scores = "accepted", None, []
    evidence = {}
    try:
        directory.mkdir(parents=True)
        build = plan["identity"]["build"]
        if request["layer"] == "buffered":
            scores, evidence = paired.measure(directory, request, build, execute)
        else:
            scores = e.simulation(directory / "run", request, build, execute)
        for row in evidence.get("members", {}).values():
            peak = max(peak, row["peak_rss_bytes"] or 0)
        check()
    except e.Invalid as exc:
        state, reason = "invalid", str(exc)
    except (ValueError, KeyError, TypeError, IndexError):
        state, reason = "invalid", "schema"
    except OSError as exc:
        state, reason = "failed", "disk" if exc.errno == 28 else "execution"
    except Stop as exc:
        state, reason = "failed", str(exc)
    except KeyboardInterrupt:
        state, reason = "interrupted", "keyboard"
    elapsed = time.monotonic() - start
    with transaction(db):
        finish(db, request, state, elapsed, elapsed * lanes, reason,
               scores if state == "accepted" else [], peak=peak, **evidence)
        final = History(db, name)
        state = final.latest[request["job"]]["state"]
        if final.control not in STOPS:
            if state == "interrupted":
                append(db, name, "pause")
            elif reason in ("memory", "disk") or (request["version"] == 4 and state != "accepted"):
                append(db, name, "exhausted", reason=reason)
    print(name, request["job"], request["attempt"], state, reason or "", flush=True)


def run(db, root, name, deadline=None):
    from .slot import exclusive
    with single_worker(root), exclusive(deadline):
        with transaction(db):
            recover(db, name)
        history = History(db, name)
        if history.control in (*STOPS, "pause"):
            return
        plan = history.plan
        e.require(e.identity() == plan["identity"], "different build or machine")
        while True:
            with transaction(db):
                if deadline and time.monotonic() >= deadline:
                    append(db, name, "exhausted", reason="time")
                    return
                reservation = reserve(db, root, name)
            if not reservation:
                return
            attempt(db, root, plan, reservation, deadline)
