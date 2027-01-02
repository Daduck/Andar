"""Portable replay of local memory and ownership costs."""
import argparse
import gzip
import json
from pathlib import Path
from statistics import median, quantiles

from . import evidence as e, handoff as h


def capture():
    with h.session(("reference", 1, 1, 50, 800, "steady", "ipc"), 60) as s:
        for role in ("local", "pong", "ping"):
            s.start(role)
            if role == "local":
                e.require(s.children[role].wait(s.left()) == 0)
        for child in s.children.values():
            e.require(child.wait(s.left()) == 0)
        return "".join(s.log(role).read_text(encoding="ascii") for role in s.children)


def replay(samples):
    expected = [(op, size, 128 << 20) for size in (8192, 64 << 20)
                for op in ("read", "write", "copy", "pages", "verify")]
    expected += [(op, n, n*100000) for n in (1, 2, 4) for op in ("separate", "shared")]
    expected += [(op, 2, 100000) for op in ("thread", "process")]
    e.require(len(samples) == 6)
    costs = {}
    for trial, data in enumerate(samples):
        for line, case in zip(data.splitlines(), expected, strict=True):
            op, size, work, ns, cycles = line.split()
            e.require((op, int(size), int(work)) == case)
            work, ns, cycles = map(int, (work, ns, cycles))
            e.require(0 < ns < 60*10**9 and (cycles == -1 or cycles > 0))
            if trial:
                costs.setdefault(op+"-"+size, []).append(
                    (work/ns if case[1] >= 8192 else ns/work, cycles/work if cycles > 0 else None))
    result = {}
    for key, values in costs.items():
        rates, cycles = zip(*values)
        e.require(all(c is None for c in cycles) or all(c is not None for c in cycles))
        result[key] = dict(quartiles=quantiles(rates, n=4, method="inclusive"),
                           cycles=median(cycles) if cycles[0] is not None else None)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("journal", type=Path)
    cli.add_argument("--capture", action="store_true")
    args = cli.parse_args()
    if args.capture:
        with gzip.open(args.journal, "xt", encoding="ascii") as f:
            json.dump([capture() for _ in range(6)], f)
    with gzip.open(args.journal, "rt", encoding="ascii") as f:
        print(e.encode(replay(json.loads(f.read(1 << 20)))))
