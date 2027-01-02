"""Frozen 7d.6 short load. Windows capture, portable offline decision."""
import argparse
import gzip
import json
import os
from pathlib import Path

from . import evidence as e, handoff, scheduled_load as ref

SEEDS = range(1001, 1006)


def schedule():
    for d in ref.DEPTHS:
        for policy in ("exact", "ipc"):
            yield "warm", d, 2, 50, 900, "steady", policy
        for _ in range(2):
            yield "aa", d, 2, 50, 900, "steady", "exact"
        for seed in SEEDS:
            for policy in (("exact", "ipc") if seed % 2 else ("ipc", "exact")):
                yield "pair", d, 2, 50, seed, "steady", policy
        for lanes in (1, 2, 4):
            for gap in (200, 50, 10, 2):
                if (lanes, gap) != (2, 50):
                    yield "sweep", d, lanes, gap, 1001, "steady", "ipc"
        yield "control", d, 2, 50, 1001, "steady", "light"
    for mode in handoff.MODES[1:]:
        yield "stress", 16, 2, 50, 1001, mode, "ipc"


def replay(case, text, samples):
    if case[-1] == "exact":
        return ref.replay(case, text, samples)
    e.require(len(samples) == 2)
    for working, peak, private in samples:
        e.require(0 < private <= peak and 0 < working <= 256 << 20)
    budget = handoff.MAPPING+sum(s[1] for s in samples)
    e.require(budget <= 512 << 20)
    row = ref.replay(case, text, max(s[0] for s in samples), shared=True)
    e.require(row["descriptors"] == 524288 and row["pool_metadata"] == 5120)
    if case[5] == "stalled":
        e.require(row["peak"] == sum(row["service"]) == 512)
    return dict(row, memory=samples, shared=handoff.MAPPING, commit_bound=budget)


def pacing():
    for index, policy in enumerate(("ipc", "pace", "ipc", "ipc")):
        yield ("warm" if index < 2 else "aa"), 16, 2, 50, 900, "steady", policy
    for seed in range(1006, 1011):
        for policy in (("ipc", "pace") if seed % 2 else ("pace", "ipc")):
            yield "diagnostic", 16, 2, 50, seed, "steady", policy


def study(path, record=False, *, diagnostic=False):
    e.require(not record or os.name == "nt")
    rows = []
    with gzip.open(path, "xt" if record else "rt", encoding="ascii") as journal:
        for case in (pacing() if diagnostic else schedule()):
            if record:
                text, memory = (ref.capture(case, "scheduled") if case[-1] == "exact"
                                else handoff.capture(case))
                journal.write(e.encode([case, text, memory])+"\n")
                journal.flush()
                e.require(path.stat().st_size < 256 << 20)
            else:
                identity, text, memory = json.loads(journal.readline(3 << 20))
                e.require(list(case) == identity)
            rows.append(replay(case, text, memory))
        if not record:
            e.require(not journal.read(1))
    return rows


def decision(rows):
    e.require([tuple(row["case"]) for row in rows] == list(schedule()))
    return ref.paired(rows, "ipc", "ipc", len(SEEDS))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("journal", type=Path)
    cli.add_argument("--capture", action="store_true")
    cli.add_argument("--decision", action="store_true")
    cli.add_argument("--pacing", action="store_true")
    args = cli.parse_args()
    e.require(not (args.decision and args.pacing))
    report = study(args.journal, args.capture, diagnostic=args.pacing)
    print(e.encode(decision(report) if args.decision else report))
