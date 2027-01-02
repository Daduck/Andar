"""Recount a private handles trace and evaluate the frozen within-host pairs."""
import argparse
import json
from pathlib import Path
from statistics import median, quantiles

from . import evidence as e

SIZES = ("1", "8", "64", "v1")


def recount(width, hot, seed, slots, ways=1, *, count=None):
    """Simulate both passes in issuance order. Parallel misses are schedule dependent."""
    opened = {}
    starts = []
    for i in range(count if count is not None else (512 if width == 1 else 256)):
        block = 127 if i < 2 else (i//2 * 7919 + seed) % ((256 if hot else 4112)-width+1)
        first = (i % 2)*4112+block
        starts.extend(range(first//128, (first+width-1)//128+1))
    for _ in range(2):
        misses = 0
        for segment in starts:
            group = opened.setdefault(segment % (slots//ways) if slots else 0, [])
            if segment not in group:
                misses += 1
                if slots:
                    if len(group) == ways:
                        group.pop(0)
                    group.append(segment)
    return len(starts), misses


def change(ref, candidate, sign=1):
    return sign*100*(ref-candidate)/ref


def band(pairs, metric):
    raw = [(a[metric], b[metric]) for a, b in pairs]
    changes = [change(r, c, -1 if metric == "qps" else 1) for r, c in raw]
    return dict(pairs=raw, changes=changes, quartiles=quantiles(changes, n=4, method="inclusive"))


def audit(lines):
    def take():
        line = next(lines, "")
        e.require(0 < len(line) < 32768, "missing or excessive observation")
        return line.strip()

    cells, copies = [], {}
    for width in (1, 16):
        label, size, duration = take().split()
        e.require((label, size) == ("copy", str(width)) and int(duration) > 0, "copy calibration")
        copies[str(width)] = int(duration)/1024
        for depth in (1, 4, 16):
            for hot in (0, 1):
                def read(seed, group, variant):
                    *identity, elapsed, calls, opened, payload = take().split(maxsplit=9)
                    expected = [depth, width, hot, seed, group, variant]
                    e.require(identity == list(map(str, expected)), "trial order")
                    elapsed, calls, opened = map(int, (elapsed, calls, opened))
                    phases, times = json.loads("["+payload.replace("] [", "], [")+"]")
                    count = 512 if width == 1 else 256
                    e.require(len(phases) == 7 and len(times) == count and elapsed > 0
                              and all(type(t) is int and t >= 0 for t in phases+times)
                              and 0 < max(times) <= elapsed, "invalid samples")
                    timed = variant.startswith("t")
                    segments, misses = recount(width, hot, seed, int(variant[1:]) if timed else 0)
                    e.require(calls == (count*width if variant == "v1" else segments), "read count")
                    if timed:
                        e.require(0 <= opened <= calls and (depth != 1 or opened == misses)
                                  and 0 < sum(phases) <= sum(times), "phase accounting")
                    else:
                        e.require(not opened and not any(phases), "unexpected timers")
                    times.sort()
                    e.require(times[count//2] > 0, "timer resolution")
                    return dict(median_ns=times[count//2], p99_ns=times[count*99//100],
                                qps=count*1e9/elapsed, opens=opened if timed else None,
                                requests=calls, phases_ns=phases if timed else None)

                a, b, *timers = [read(42, "cal", v) for v in ("0", "0", "t0", "t1", "t8", "t64")]
                aa = change(a["median_ns"], b["median_ns"])
                results = {v: [] for v in SIZES}
                for seed in range(43, 48):
                    for v in SIZES:
                        order = ["0", v] if seed % 2 else [v, "0"]
                        trial = {arm: read(seed, v, arm) for arm in order}
                        results[v].append((trial["0"], trial[v]))
                comparisons = {}
                for v, pairs in results.items():
                    report = {k: band(pairs, k) for k in ("median_ns", "p99_ns", "qps")}
                    low, mid, high = report["median_ns"]["quartiles"]
                    if abs(aa) > 5 or low <= 0 <= high:
                        verdict = "inconclusive"
                    elif low > 0 and mid > 5 and min(report[k]["quartiles"][1] for k in ("p99_ns", "qps")) >= -5:
                        verdict = "gain"
                    else:
                        verdict = "loss" if high < 0 else "no recommendation"
                    comparisons[v] = dict(report, verdict=verdict)
                cells.append(dict(width=width, hot=bool(hot), depth=depth, baseline=[a, b],
                                  aa_pct=aa, timer_delta_pct=change(b["median_ns"], timers[0]["median_ns"]),
                                  timers=timers, comparisons=comparisons))
    e.require(next(lines, None) is None, "unexpected trailing observation")
    return dict(cells=cells, copy_ns=copies)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("samples", type=Path)
    path = cli.parse_args().samples
    e.require(path.stat().st_size <= 16*1024**2, "oversize journal")
    with path.open(encoding="ascii") as lines:
        print(e.encode(audit(lines)))
