"""Capture or replay a single-host 6a.2 sweep with strict arm and pair identities."""
import argparse
import hashlib
import json
from pathlib import Path

from . import evidence as e, frozen, handles, pressure, segment_study, slot

METRICS = ("p50", "p95", "p99", "qps")


def sample(line, case, seed, group, variant):
    width, depth, hot, cap = case
    e.require(0 < len(line) < 32768, "missing or excessive observation")
    *identity, elapsed, calls, opened, payload = line.split(maxsplit=9)
    expected = (depth, width, hot, seed, group, variant)
    e.require(identity == list(map(str, expected)), "trial order")
    elapsed, calls, opened = map(int, (elapsed, calls, opened))
    phases, times = json.loads("["+payload.replace("] [", "], [")+"]")
    n = 2048 if group in ('stripe', 'chunks') else (512 if width == 1 else 256)
    e.require(len(phases) == 8 and len(times) == n and elapsed > 0
              and all(type(t) is int and t >= 0 for t in phases+times)
              and 0 < max(times) <= elapsed and sum(times) <= depth*elapsed, "invalid samples")
    count, misses = handles.recount(width, hot, seed, cap, 2 if "2-" in variant else 1, count=n)
    e.require(calls == count, "request count")
    timed = variant.startswith("t")
    if timed:
        e.require(0 <= opened <= calls and (depth != 1 or opened == misses)
                  and 0 < sum(phases) <= sum(times), "phase accounting")
    else:
        e.require(not opened and not any(phases), "unexpected timers")
    times.sort()
    e.require(times[n//2] > 0, "timer resolution")
    return dict(p50=times[n//2], p95=times[n*95//100], p99=times[n*99//100],
                qps=n*1e9/elapsed, requests=calls, opens=opened if timed else None,
                phases_ns=phases if timed else None)


def cell(lines, case):
    width, depth, hot, cap = case
    ref = str(cap)
    variants = [f"{i}-{cap}" for i in (1, 2)]

    def read(seed, group, arm):
        return sample(next(lines, ""), case, seed, group, arm)

    a, b = [read(48, ref, ref) for _ in range(2)]
    aa = handles.change(a["p50"], b["p50"])
    profiles = {arm: read(48, ref, "t"+arm) for arm in [ref]+variants}
    pairs = {v: [] for v in variants}
    for seed in range(49, 54):
        for v in variants:
            order = (ref, v) if seed % 2 else (v, ref)
            rows = {arm: read(seed, v, arm) for arm in order}
            pairs[v].append((rows[ref], rows[v]))
    results = {v: {m: handles.band(pairs[v], m) for m in METRICS} for v in variants}
    return dict(width=width, depth=depth, hot=bool(hot), cap=cap, controls=[a, b],
                aa_pct=aa, profiles=profiles, results=results)


def audit(lines):
    cells = []
    for width in (1, 16):
        label, size, duration = next(lines, "").split()
        e.require((label, size) == ("copy", str(width)) and int(duration) > 0, "copy calibration")
        for depth in (1, 4, 16):
            for hot in (0, 1):
                for cap in (8, 64):
                    cells.append(cell(lines, (width, depth, hot, cap)))
    e.require(next(lines, None) is None, "trailing data")
    primary = cells[-1]
    decisions = {}
    for ways in ("1", "2"):
        low, mid, high = primary["results"][ways+"-64"]["p99"]["quartiles"]
        losses = sum(m["quartiles"][1] < -5 for c in cells
                     for m in c["results"][f"{ways}-{c['cap']}"].values())
        unstable = sum(abs(c["aa_pct"]) > 5 for c in cells)
        verdict = ("inconclusive" if abs(primary["aa_pct"]) > 5 or low <= 0 <= high else
                   "gain" if mid > 5 and low > 0 else "no gain")
        decisions[ways] = dict(primary=verdict, losses=losses, unstable=unstable,
                               eligible=verdict == "gain" and not losses and not unstable)
    return dict(cells=cells, decisions=decisions)


def schedule(lines):
    def read(seed, group):
        return sample(next(lines, ""), (16, 16, 1, 64), seed, group, "2-64")

    a, b = read(66, "stripe"), read(66, "stripe")
    aa = handles.change(a["p50"], b["p50"])
    pairs = []
    for seed in range(67, 72):
        order = ("stripe", "chunks") if seed % 2 else ("chunks", "stripe")
        rows = {group:read(seed, group) for group in order}
        pairs.append((rows["stripe"], rows["chunks"]))
    e.require(next(lines, None) is None, "trailing data")
    results = {m:handles.band(pairs, m) for m in METRICS}
    low, mid, high = results["p99"]["quartiles"]
    losses = [m for m in METRICS if results[m]["quartiles"][1] < -5]
    verdict = ("inconclusive" if abs(aa) > 5 or low <= 0 <= high else
               "gain" if mid > 5 and low > 0 else "no gain")
    return dict(controls=[a, b], aa_pct=aa, results=results, losses=losses,
                verdict=verdict, eligible=verdict == "gain" and not losses)


def replay(root, *, longer=False):
    meta = pressure.read(root/"cpu.json")
    path = root/"samples.txt"
    e.require(0 < path.stat().st_size <= 16*1024**2, "sample budget")
    raw = path.read_bytes()
    e.require(hashlib.sha256(raw).hexdigest() == meta["sha256"]
              and 0 < meta["cpu_seconds"] < (180 if longer else 1200)*16, "capture metadata")
    evaluate = schedule if longer else audit
    return dict(meta=meta, **evaluate(iter(raw.decode("ascii").splitlines())))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--capture", action="store_true")
    cli.add_argument("--schedule", action="store_true", help="long hot-range assignment diagnostic")
    args = cli.parse_args()
    root = args.root
    if args.capture:
        with slot.exclusive():
            root.mkdir(parents=True)
            pressure.resources(root)
            binary = frozen.BINARY.with_name("handles"+frozen.BINARY.suffix)
            flag, seconds = ("--schedule", 180) if args.schedule else ("--contention", 1200)
            raw, cpu = segment_study.capture([binary, root/"fixture", flag], seconds)
            (root/"samples.txt").write_bytes(raw)
            e.require(sum(f.stat().st_size for f in root.rglob("*") if f.is_file()) < 2**30,
                      "file budget")
            pressure.save(root/"cpu.json", dict(cpu_seconds=cpu, sha256=hashlib.sha256(raw).hexdigest()))
    print(e.encode(replay(root, longer=args.schedule)))
