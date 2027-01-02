"""7d.2 ordered capacity model. Positions are not hardware timestamps."""
import argparse
import hashlib
import json
from pathlib import Path
import random

from bench.observer import shadow_volume
from . import evidence as e

CONFIRMATION = "54d20fbe49adeb33c4a8cd74a8b7be12c10aaca25285a9e044e4402bbd1a6d47"
CAPS = (32, 128, 512, 2048)


def simulate(members, pages, horizon, policy, *, partitions=1):
    """Release even when an intervening arrival was refused."""
    e.require(pages in CAPS and horizon in (8, 64, 128) and policy in ("fixed", "exact", "split"))
    e.require(partitions in (1, 4, 16) and (policy == "split" or partitions == 1))
    fixed = policy == "fixed"
    budget = pages // partitions
    used = area = peak = refused = lost = offered = count = 0
    for widths, owners in members:
        e.require(widths and 1 <= min(widths) <= max(widths) <= 16)
        e.require(owners is None or (len(owners) == len(widths) and max(owners) < partitions))
        e.require(partitions == 1 or owners is not None)
        slots = [(0, 0)] * horizon
        loads = [0] * partitions
        used = 0
        count += len(widths)
        offered += sum(widths)
        for i, width in enumerate(widths):
            index = i % horizon
            previous, old = slots[index]
            used -= old
            loads[previous] -= old
            owner = 0 if owners is None else owners[i]
            cost = 16 if fixed else width
            if loads[owner] + cost > budget:
                lost += width
                refused += 1
                cost = 0
            slots[index] = (owner, cost)
            loads[owner] += cost
            used += cost
            area += used
            if used > peak:
                peak = used
        e.require(sum(loads) == used == sum(n for _, n in slots))
    e.require(count > 0 and peak <= pages)
    return dict(pages=pages, horizon=horizon, policy=policy, partitions=partitions,
                requests=count, offered=offered, refused=refused, lost=lost,
                peak=peak, area=area, mean=round(area/count, 4))


def select(rows):
    expected = {(p, k, h) for p in CAPS for k in ("fixed", "exact") for h in (8, 64)}
    e.require(len(rows) == len(expected) and
              {(r["pages"], r["policy"], r["horizon"]) for r in rows} == expected)
    loss, pages, exact = min(
        (sum(r["lost"] for r in rows if r["pages"] == p and r["policy"] == k),
         p, k == "exact") for p in CAPS for k in ("fixed", "exact"))
    return dict(lost=loss, pages=pages, policy="exact" if exact else "fixed")


def screen(report, matrix):
    raw = report.read_bytes()
    e.require(hashlib.sha256(raw).hexdigest() == CONFIRMATION, "7c.3 review")
    members = []
    volume = shadow_volume.retention(json.loads(raw), matrix, members=members)
    e.require(len(members) == 40 and sum(map(len, members)) == 3551470
              and sum(map(sum, members)) == 5326080
              and sum(r["batches"] for r in volume) == 77351)
    source = [(widths, None) for widths in members]
    rows = [simulate(source, pages, horizon, policy) for pages in CAPS
            for horizon in (8, 64) for policy in ("fixed", "exact")]
    return dict(report=CONFIRMATION, rows=rows, choice=select(rows),
                widths=[hashlib.sha256(m).hexdigest() for m in members])


def synthetic(seed, depth, skew):
    rng = random.Random(seed)
    widths, owners = bytearray(), bytearray()
    for i in range(4096):
        phase = i % 512
        widths.append(1 if phase < 128 else 16 if phase < 192 else 1 + int(16*rng.random()))
        owners.append(0 if skew and i % 4 else int(depth*rng.random()))
    return widths, owners


def read_screen(screen_file):
    raw = screen_file.read_bytes().replace(b"\r\n", b"\n")
    e.require(hashlib.sha256(raw).hexdigest() ==
              "a245e4107871412e025fe5a55a6f13901a033a2c25a3cf8a5139332508411d3e", "screen")
    result = json.loads(raw)
    e.require(result["choice"] == select(result["rows"]) == dict(lost=0, policy="exact", pages=512))
    return result


def validate(screen_file):
    read_screen(screen_file)
    rows = []
    for depth in (1, 4, 16):
        for skew in (False, True):
            for seed in range(701, 706):
                widths, owners = synthetic(seed, depth, skew)
                for horizon in (8, 64, 128):
                    for policy, pages in (("fixed", 32), ("exact", 512), ("split", 512), ("exact", 2048)):
                        split = policy == "split"
                        row = simulate([(widths, owners if split else None)], pages, horizon, policy,
                                       partitions=depth if split else 1)
                        rows.append(dict(row, depth=depth, skew=skew, seed=seed))
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    cli.add_argument("matrix", nargs="?", type=Path)
    cli.add_argument("--validate", action="store_true", help="use the frozen screen as the report")
    args = cli.parse_args()
    if args.validate != (args.matrix is None):
        cli.error("provide a confirmation and matrix, or --validate and a screen")
    print(e.encode(validate(args.report) if args.validate else screen(args.report, args.matrix)))
