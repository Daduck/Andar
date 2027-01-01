"""Local-only 7c.1 rehearsal. Real isolated SQL, reserved probe tickets, no verdict."""
import argparse
from pathlib import Path
import shutil
import subprocess
import sys

from bench.observer import check_cost
from . import activity, evidence as e, forward_units, pressure, range_cost, slot


def number(name):
    return 2 if name == forward_units.UNITS[0] else 1


def capture(path, inputs, name, attempt):
    runs = path/"runs"
    root, prior = runs/"trial", runs/"prior"
    prior.mkdir(parents=True)
    for filename in [*range_cost.FORWARD_INPUTS, "request.json", "build.json"]:
        shutil.copyfile(inputs/filename, prior/filename)
    simulate = attempt < number(name)
    opts = dict(fixed=True, forwarding=True, unit=name, attempt=attempt, rehearsal=True)
    with slot.exclusive():
        try:
            result = range_cost.study(root, prior, archive=inputs/"mapped.tar", relay=inputs/"relay", **opts)
        except e.Invalid as exc:
            if not simulate or str(exc) != "host admission":
                raise
            return
        e.require(not simulate, "expected refusal")
        pressure.save(root/"pending.json", result)
        host = path/"host.log"
        shutil.copyfile(host, runs/"host.log")
        for letter in ("a", "b"):
            replay = range_cost.study(root, prior, host=host, **opts)
            e.require(replay == result, "different local replay")
            (runs/f"review-{letter}.json").write_bytes(e.encode(replay).encode()+b"\n")
        recount = check_cost.check(root, result, pressure.read(runs/"ref.json"), host, rehearsal=True)
        pressure.save(runs/"check.json", recount)


def run(root, inputs, name):
    (method, width), = activity.schedule(True, name)
    for attempt in range(1, number(name)+1):
        path = root/name/str(attempt)
        path.mkdir(parents=True)
        refuse = attempt < number(name)
        keys = list(activity.tickets("0"*32, method, width, cost=True))
        if refuse:
            keys = keys[:1]
        print(name, attempt, "simulated refusal" if refuse else "local SQL", flush=True)
        cmd = [sys.executable, "-m", "lab.rehearsal", root, "--inputs", inputs,
               "--unit", name, "--child", str(attempt)]
        with (path/"host.log").open("xb") as host, subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stdin=subprocess.PIPE) as child:
            for key in keys:
                e.require(child.stdout.readline().strip() == key.encode(), "missing rehearsal request")
                # Sentinel counters for an in-process test fixture. No physical host sample.
                answer = f"{key} {'busy' if refuse else 'clear'} 1 0 0 0\n".encode()
                host.write(answer)
                host.flush()
                child.stdin.write(answer)
                child.stdin.flush()
            child.stdin.close()
            e.require(not child.stdout.read(1) and child.wait() == 0, "rehearsal child failed")
        if refuse:
            trial = path/"runs"/"trial"
            forward_units.refusal(path, name, pressure.read(trial/"request.json"))
        else:
            e.require((path/"runs"/"check.json").is_file(), "missing independent check")
    forward_units.attempts(root/name, name, rehearsal=True)
    print(name, "rehearsed", flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--unit", choices=forward_units.UNITS)
    cli.add_argument("--inputs", type=Path)
    cli.add_argument("--child", type=int, choices=(1, 2), help=argparse.SUPPRESS)
    args = cli.parse_args()
    if args.inputs and args.unit:
        if args.child:
            capture(args.root/args.unit/str(args.child), args.inputs, args.unit, args.child)
        else:
            run(args.root, args.inputs, args.unit)
    elif not (args.unit or args.inputs or args.child):
        with slot.exclusive():
            print(e.encode(forward_units.replay(args.root, rehearsal=True)))
    else:
        cli.error("provide both --unit and --inputs to rehearse, or neither to replay")
