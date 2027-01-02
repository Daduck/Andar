"""Run the private PostgreSQL 19.0 metadata probe on a fresh synthetic cluster."""
import argparse
import hashlib
from pathlib import Path

from . import evidence as e, isolated, pressure, slot

SCRIPT = e.ROOT/"bench/observer/window.sh"


METHODS = ("sync", "worker", "lock", "rowlock", "lifetime")


def capture(root, build, method):
    e.require(method in METHODS)
    script = SCRIPT if method in ("sync", "worker") else SCRIPT.with_name("window_lock.sh")
    program = script.read_text()
    if method == "lifetime":
        prefix, marker, _ = program.partition('tests="plain frozen"')
        e.require(marker)
        program = prefix + SCRIPT.with_name("lifetime.sh").read_text()
    with slot.exclusive():
        isolated.prepare(root)
        e.require(0 < build.stat().st_size <= 256 << 20)
        payload = build.read_bytes()
        (root/"build.sha256").write_text(hashlib.sha256(payload).hexdigest())
        isolated.execute(root, 512, 900, "method="+method+"\n"+program, payload)
        output = root/"output"
        e.require(output.stat().st_size <= 8 << 20)
        pressure.save(root/"receipt.json", dict(sha256=hashlib.sha256(output.read_bytes()).hexdigest()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("build", type=Path, help="trusted private build tar")
    cli.add_argument("method", choices=METHODS)
    args = cli.parse_args()
    capture(args.root, args.build, args.method)
