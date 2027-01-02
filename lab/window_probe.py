"""Run the private PostgreSQL 19.0 metadata probe on a fresh synthetic cluster."""
import argparse
import contextlib
import time
import hashlib
from pathlib import Path

from . import evidence as e, handoff, isolated, pressure, slot

SCRIPT = e.ROOT/"bench/observer/window.sh"


METHODS = ("sync", "worker", "lock", "rowlock", "lifetime", "overlap", "seal")


def capture(root, build, method):
    e.require(method in METHODS)
    script = SCRIPT if method in ("sync", "worker") else SCRIPT.with_name("window_lock.sh")
    program = script.read_text()
    if method in ("lifetime", "overlap", "seal"):
        prefix, marker, _ = program.partition('tests="plain frozen"')
        e.require(marker)
        name = "transaction_seal.sh" if method == "seal" else "lifetime.sh"
        program = prefix + SCRIPT.with_name(name).read_text()
    with slot.exclusive():
        isolated.prepare(root)
        e.require(0 < build.stat().st_size <= 256 << 20)
        payload = build.read_bytes()
        if method == "seal":
            e.require(hashlib.sha256(payload).hexdigest() ==
                      "f1f0476af015a3a937a7afc3ae8acb7b82be660080d9cc2fa0f280635f1f4475", "stock build")
        (root/"build.sha256").write_text(hashlib.sha256(payload).hexdigest())
        program = "method="+method+"\n"+program
        if method == "overlap":
            overlap(root, program, payload)
        else:
            isolated.execute(root, 512, 900, program, payload)
        output = root/"output"
        e.require(output.stat().st_size <= 8 << 20)
        pressure.save(root/"receipt.json", dict(sha256=hashlib.sha256(output.read_bytes()).hexdigest()))


def overlap(root, program, payload):
    """Suspend synthetic copies across real holder death in a separate container."""
    case = ("loss", 1, 1, 50, 900, "steady", "ipc")
    with contextlib.ExitStack() as stack:
        sessions = []
        for hook, target in (("copy", "writer"), ("compare", "reader")):
            s = stack.enter_context(handoff.session(case, 30))
            for role in handoff.ROLES:
                s.start(role, hook if role == target else "-")
            s.marker(target, "park "+hook)
            sessions.append((s, target, hook))
        isolated.execute(root, 512, 25, program, payload)
        with (root/"output").open("a", encoding="ascii", newline="") as log:
            for s, target, hook in sessions:
                start = time.monotonic()
                s.marker(target, "park "+hook)
                s.control("retire")
                child = s.children[target]
                child.communicate(input=b"go\\n", timeout=s.left())
                e.require(child.returncode == 76)
                s.reap()
                s.control("seal", code=76)
                held, pending = map(int, s.control("retire").split())
                e.require(held > 0 and bool(pending) == (target == "reader"))
                handoff.remove(s.path)
                e.require(time.monotonic()-start <= 5 and s.left() > 0)
                log.write(f"discard {hook} {held} {pending}\n")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("build", type=Path, help="trusted private build tar")
    cli.add_argument("method", choices=METHODS)
    args = cli.parse_args()
    capture(args.root, args.build, args.method)
