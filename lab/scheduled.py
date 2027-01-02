"""Fixed arrivals for 7d.4. Model microseconds are assumptions, never SQL times."""
import argparse
import hashlib
import heapq
import itertools
import json
from pathlib import Path

from bench.observer import shadow_volume
from . import evidence as e, shadow_capacity

COUNT = 2048
DEPTHS = (1, 4, 16)
MODES = ("steady", "burst", "skew", "slow", "periodic")
POLICIES = ("fixed", "exact", "protected")
GAPS = (2, 10, 50)
SEEDS = range(901, 906)


def request(i, depth, gap, seed, mode):
    owner = (0 if i % 4 else (i//4) % depth) if mode == "skew" else i % depth
    due = (i - i % 32 if mode == "burst" else i)*gap
    group = i//16
    if 1101 <= seed <= 1105:
        block, row = divmod(group, 16)
        group = block + (row ^ (row//2))
    width = 1 + (i*5 + group*(2*seed+1) + seed) % 16
    return owner, due, width


def model(depth, consumers, gap, seed, mode, policy, widths=None):
    e.require(depth in DEPTHS and consumers in (1, 2, 4) and gap > 0
              and mode in MODES and policy in POLICIES)
    reserved = 16 if policy == "protected" else 0
    free = (32 if policy == "fixed" else 512) - depth*reserved
    personal = [reserved]*depth
    available = [0]*consumers
    pending = []
    offered, missed = [0]*depth, [0]*depth
    lost = refused = peak = 0
    for i in range(COUNT):
        owner, due, width = request(i, depth, gap, seed, mode)
        if widths is not None:
            width = widths[i]
            e.require(1 <= width <= 16)
        offered[owner] += width
        while pending and pending[0][0] <= due:
            _, who, local, shared = heapq.heappop(pending)
            personal[who] += local
            free += shared
        need = 16 if policy == "fixed" else width
        own = min(need, personal[owner])
        if need-own > free:
            missed[owner] += width
            lost += width
            refused += 1
            continue
        personal[owner] -= own
        free -= need-own
        lane = i % consumers
        start = max(due, available[lane])
        pause = 2000 if mode == "periodic" and (i//consumers+1) % 128 == 0 else 0
        available[lane] = start + (2+width)*(8 if mode == "slow" else 1) + pause
        heapq.heappush(pending, (available[lane], owner, own, need-own))
        peak = max(peak, len(pending))
    e.require(free + sum(s for _, _, _, s in pending) ==
              (32 if policy == "fixed" else 512) - depth*reserved)
    e.require(sum(personal) + sum(n for _, _, n, _ in pending) == reserved*depth)
    worst = min((n-l)*1_000_000//n for n, l in zip(offered, missed))
    return dict(case=[depth, consumers, gap, seed, mode, policy], offered=sum(offered),
                refused=refused, lost=lost, worst_ppm=worst, peak_ranges=peak,
                drain_us=max(available)-due if max(available) > due else 0)


def grid(seeds):
    return [model(*case) for case in itertools.product(
        DEPTHS, (1, 2, 4), GAPS, seeds, MODES, POLICIES)]


def select(rows):
    scores = []
    for policy in POLICIES[1:]:
        cells = [r for r in rows if r["case"][-1] == policy]
        scores.append((sum(r["lost"] for r in cells), -min(r["worst_ppm"] for r in cells),
                       policy))
    return min(scores)[-1]


def historical(root, previous):
    raw = (root/"confirmation.json").read_bytes()
    e.require(hashlib.sha256(raw).hexdigest() == shadow_capacity.CONFIRMATION)
    prior = shadow_capacity.read_screen(previous)
    members = []
    shadow_volume.retention(json.loads(raw), root/"forward-matrix", members=members)
    e.require(len(members) == 40 and [hashlib.sha256(m).hexdigest() for m in members]
              == prior["widths"])
    return [model(16, 2, gap, j, "steady", policy, member)
            for j, member in enumerate(members) for gap in GAPS for policy in POLICIES]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--history", nargs=2, type=Path, metavar=("ROOT", "OLD_SCREEN"))
    cli.add_argument("--holdout", action="store_true")
    args = cli.parse_args()
    e.require(bool(args.history) != args.holdout)
    if args.holdout:
        print(e.encode(grid(SEEDS)))
    else:
        rows = grid([811])
        print(e.encode(dict(choice=select(rows), screen=rows, history=historical(*args.history))))
