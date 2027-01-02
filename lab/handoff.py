"""Private supervisor of synthetic page_queue processes. No PID-based recovery."""
import contextlib
import ctypes
import os
from pathlib import Path
import secrets
import subprocess as sp
import tempfile
import time

from . import evidence as e

EXE = e.ROOT/"target/release/examples"/("page_queue.exe" if os.name == "nt" else "page_queue")
MODES = ("steady", "burst", "skew", "slow", "periodic", "stalled")
MAPPING = (4 << 20) + 524288 + 5120
FAULTS = ("before", "reserved", "copy", "copied", "published", "reading", "compare",
          "release", "both", "delayed", "coordinator", "corrupt")
ROLES = ("writer", "reader")


def memory(child):
    """Windows process peaks. Never add two working sets as physical memory."""
    c = ctypes

    class Counters(c.Structure):
        _fields_ = [("size", c.c_uint32), ("faults", c.c_uint32),
                    ("working", c.c_size_t), ("other", c.c_size_t * 6),
                    ("peak_commit", c.c_size_t), ("private", c.c_size_t)]

    m = Counters()
    e.require(c.windll.psapi.GetProcessMemoryInfo(c.c_void_p(int(child._handle)),
                                                 c.byref(m), c.sizeof(m)))
    e.require(0 < m.private <= m.peak_commit and m.working > 0)
    return [m.working, m.peak_commit, m.private]


def remove(path, unlink=Path.unlink):
    for attempt in range(3):
        try:
            unlink(path)
            return
        except PermissionError:
            if attempt == 2:
                raise
            time.sleep(.02)


class Session:
    def __init__(self, path, case, seconds, records):
        self.path = path
        self.epoch = secrets.randbits(63)+1
        self.children = {}
        self.deadline = time.monotonic()+seconds
        _, d, lanes, gap, seed, mode, strategy = case
        args = [d, lanes, gap, seed, MODES.index(mode), int(strategy == "light"), records]
        e.require(int(self.control("init", *args)) == MAPPING == path.stat().st_size)

    def left(self):
        left = self.deadline-time.monotonic()
        if left <= 0:
            raise TimeoutError("child budget")
        return left

    def command(self, action, *args, stale=False):
        return [EXE, "ipc", self.path, str(self.epoch+int(stale)), action, *map(str, args)]

    def control(self, action, *args, code=0, stale=False):
        p = sp.run(self.command(action, *args, stale=stale), timeout=min(5, self.left()),
                   stdin=sp.DEVNULL, stdout=sp.PIPE, text=True)
        e.require(p.returncode == code, action)
        return p.stdout

    def log(self, role):
        return self.path.with_name(role)

    def start(self, role, fault="-", sample=False, fixture=None):
        e.require(role not in self.children)
        with self.log(role).open("xb") as out:
            env = dict(os.environ)
            env.pop("ANDAR_SAMPLE_RSS", None)
            if sample:
                env["ANDAR_SAMPLE_RSS"] = "1"
            self.children[role] = sp.Popen(self.command(role, fault, fixture), stdin=sp.PIPE,
                                           stdout=out, env=env)

    def marker(self, role, line):
        child = self.children[role]
        with self.log(role).open("rb", buffering=0) as f:
            while True:
                self.left()
                e.require(child.poll() is None, "early exit")
                size = os.fstat(f.fileno()).st_size
                e.require(size < 2 << 20)
                f.seek(max(0, size-64))
                if f.read().splitlines()[-1:] == [line.encode()]:
                    return
                time.sleep(.003)

    def terminate(self, role):
        child = self.children[role]
        e.require(child.poll() is None, "unexpected exit")
        child.kill()
        e.require(child.wait(min(5, self.left())) != 0)

    def reap(self):
        for child in self.children.values():
            if child.poll() is None:
                child.kill()
        for child in self.children.values():
            child.wait(5)
            child.stdin.close()


@contextlib.contextmanager
def session(case, seconds, records=0):
    # No automatic recursive deletion on an uncertain wait or failed removal.
    root = Path(tempfile.mkdtemp(prefix="andar-private-"))
    s = Session(root/"arena", case, seconds, records)
    try:
        yield s
    finally:
        s.reap()
        if s.path.exists():
            remove(s.path)
        for role in s.children:
            s.log(role).unlink()
        root.rmdir()


def capture(case, sample=True, *, hooks=None):
    with session(case, 60) as s:
        if hooks is None:
            hooks = ("pace" if case[-1] == "pace" else "-",)*2
        for role, hook in zip(ROLES, hooks, strict=True):
            s.start(role, hook, sample=sample)
        resources = []
        if sample:
            for role in ROLES:
                s.marker(role, "sample")
                resources.append(memory(s.children[role]))
            for role in ROLES:
                s.children[role].stdin.write(b"\n")
                s.children[role].stdin.flush()
        for role in ROLES:
            e.require(s.children[role].wait(s.left()) == 0, "unfinished")
        header = s.control("seal")
        s.control("seal", code=76)
        s.control("writer", "-", code=76)
        logs = [s.log(role).read_text(encoding="ascii") for role in ROLES]
        if sample:
            e.require(all(t.endswith("sample\n") for t in logs))
        return header+"".join(t.removesuffix("sample\n") for t in logs), resources


def fault(name):
    case = ("fault", 1, 1, 50, 900, "steady", "ipc")
    with session(case, 30) as s:
        s.control("init", code=76)
        s.control("writer", "-", stale=True, code=76)
        writer = name if name in FAULTS[:5]+("corrupt",) else {
            "delayed": "copy", "both": "published"}.get(name, "-")
        reader = name if name in FAULTS[5:8] else ("reading" if name == "both" else "-")
        for role, hook in zip(ROLES, (writer, reader)):
            s.start(role, hook)
        if name == "coordinator":
            for child in s.children.values():
                e.require(child.wait(s.left()) == 0)
            s.start("park-seal")
            s.marker("park-seal", "park coordinator")
            s.terminate("park-seal")
        elif name == "corrupt":
            e.require(s.children["reader"].wait(s.left()) == 77)
        else:
            for role, hook in zip(ROLES, (writer, reader)):
                if hook != "-":
                    s.marker(role, "park "+hook)
                    s.control(role, "-", code=76)
            for role, hook in zip(ROLES, (writer, reader)):
                if hook != "-" and name != "delayed":
                    s.terminate(role)
        start = time.monotonic()
        s.control("retire")
        if name == "delayed":
            child = s.children["writer"]
            time.sleep(.05)
            e.require(child.poll() is None)
            s.control("writer", "-", code=76)
            child.communicate(input=b"go\n", timeout=s.left())
            e.require(child.returncode == 76)
        s.reap()
        # A stopped generation can contain orphan tickets. Never free them in place.
        final = s.control("retire")
        e.require(s.control("retire") == final)
        held, pending = map(int, final.split())
        e.require(0 <= held <= 512 and 0 <= pending <= held)
        if name in ("before", "coordinator"):
            e.require(held == pending == 0)
        elif name in ("reserved", "copy", "copied", "delayed"):
            e.require(held == 5 and pending == 0)
        elif name != "published":
            e.require(held >= 5 and pending > 0)
        for action in ("writer", "reader", "seal"):
            s.control(action, "-", code=76)

        def interrupted(path):
            nonlocal attempts
            attempts += 1
            if attempts <= 2:
                raise PermissionError
            path.unlink()

        attempts = 0
        remove(s.path, interrupted)
        e.require(attempts == 3 and not s.path.exists())
    elapsed = time.monotonic()-start
    e.require(elapsed <= 5, "cleanup")
    return dict(name=name, held=held, pending=pending, cleanup_ms=round(elapsed*1000, 3),
                admitted=0, residual=0)


def checks():
    rows = [fault(name) for name in FAULTS]
    # Require real new allocations after retirement and capacity exhaustion.
    for mode in ("stalled", "steady"):
        text, _ = capture(("control", 1, 1, 50, 900, mode, "ipc"), sample=False)
        lines = [line.split() for line in text.splitlines()]
        offers = [r for r in lines if r[0] == "offer"]
        matches = [int(r[1]) for r in lines if r[0] == "match"]
        e.require([int(r[1]) for r in offers] == list(range(2048)))
        e.require(matches == [int(r[1]) for r in offers if r[7] == "1"])
        if mode == "stalled":
            e.require(sum(int(r[3]) for r in offers if r[7] == "1") == 512)
        else:
            e.require(matches)
    return rows


if __name__ == "__main__":
    print(e.encode(checks()))
