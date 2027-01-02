"""Finite pause controls. No continuous qualification or automatic retry."""
import argparse
import gzip
import json
import os
from pathlib import Path

from . import evidence as e, handoff, process_load
from .shadow_load import percentiles

CUT = 1024
RESUME = CUT*50000 + 8000000


def schedule():
    for depth in (1, 16):
        for kind, policy in (("warm", "pace"), ("warm", "rotate"),
                             ("aa", "pace"), ("aa", "pace")):
            yield kind, depth, 2, 50, 900, "steady", policy
        groups = ["normal", "observer"]
        if depth == 16:
            groups.extend(("one", "all", "reader"))
        for kind in groups:
            other = "light" if kind == "observer" else "rotate"
            for seed in range(1101, 1106):
                for policy in (("pace", other) if seed%2 else (other, "pace")):
                    yield kind, depth, 2, 50, seed, "steady", policy


def confirmation():
    for depth in (1, 16):
        for policy in ("rotate", "sixteen"):
            yield "warm", depth, 2, 50, 900, "steady", policy
        for seed in (900, *range(1101, 1106)):
            for repeat in range(12):
                pair = ("rotate", "rotate" if seed == 900 else "sixteen")
                if (seed + repeat)%2 == 0:
                    pair = pair[::-1]
                for pos, policy in enumerate(pair):
                    yield f"block-{repeat}-{pos}", depth, 2, 50, seed, "steady", policy
    for case in schedule():
        if case[0] in ("one", "all", "reader"):
            yield (*case[:-1], "rotate" if case[-1] == "pace" else "sixteen")


def hooks(case):
    kind, *_, policy = case
    writer = {"one": "pace-one", "all": "pace-all"}.get(kind, "pace")
    if kind == "reader":
        return writer, "hold" if policy == "pace" else policy+"-hold"
    return writer, "pace" if policy == "light" else policy


def trace(case, text):
    # The shared replay has already checked schedule, actor order, membership,
    # completion, memory and every refusal. Keep the timing cuts independent.
    kind, depth, *_, policy = case
    offers = {}
    reads = {}
    for line in text.splitlines():
        if line.startswith("offer "):
            i, _, width, issue, _, sent, ok, *_ = map(int, line.split()[1:])
            offers[i] = width, issue, sent, ok
        if line.startswith("match "):
            i, got, done = map(int, line.split()[1:])
            reads[i] = got, done
    if kind in ("one", "all"):
        count = depth if kind == "all" else 1
        e.require(all(offers[i][1] >= RESUME for i in range(CUT, CUT+count)), "early producer")
    even = [i for i in reads if i%2 == 0]
    if kind == "reader":
        e.require(len(even) > CUT//2 and reads[even[CUT//2]][0] >= RESUME, "early reader")
    if policy in ("pace", "light"):
        e.require(even == sorted(even) and
                  (odd := [i for i in reads if i%2]) == sorted(odd), "reordered reference")
    # sent precedes release publication. got follows acquire. Across this
    # conservative interval no completed copy could have released its pages.
    queued = [sum(offers[i][0] for i, (got, _) in reads.items()
                  if i%2 == lane and offers[i][2] < RESUME < got) for lane in (0, 1)]
    failed = [issue for _, issue, _, ok in offers.values() if not ok]
    return dict(waiting=queued, first_refusal=min(failed, default=None),
                before_resume=sum(at < RESUME for at in failed),
                later_even_reads=sum(i > CUT and reads[i][1] < RESUME for i in even),
                service_ns=percentiles([done-got for got, done in reads.values()]),
                service_total=sum(done-got for got, done in reads.values()))


def study(path, capture=False, *, confirm=False):
    e.require(not capture or os.name == "nt")
    rows = []
    with gzip.open(path, "xt" if capture else "rt", encoding="ascii") as journal:
        for case in confirmation() if confirm else schedule():
            if capture:
                text, memory = handoff.capture(case, hooks=hooks(case))
                journal.write(e.encode([case, text, memory])+"\n")
                journal.flush()
                e.require(path.stat().st_size < 256 << 20)
            else:
                identity, text, memory = json.loads(journal.readline(3 << 20))
                e.require(identity == list(case), "case order")
            row = process_load.replay(case, text, memory)
            rows.append(dict(row, **trace(case, text)))
        if not capture:
            e.require(not journal.read(1))
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("journal", type=Path)
    cli.add_argument("--capture", action="store_true")
    cli.add_argument("--confirm", action="store_true")
    args = cli.parse_args()
    print(e.encode(study(args.journal, args.capture, confirm=args.confirm)))
