# 7b.1 · Longer stock controls missed the stability gate

**Decision.** Do not time a candidate under this protocol. Five of twelve
pairs exceeded the [registered 5% limit](observer-quiet.md) on the same
unmodified server. The remaining seven do not qualify a subset. Binary
capture can still be checked for correctness and loss. Keep
[7c on hold](../docs/decisions/0016-range-observer.md).

## Results

Revision `fd8e7d2` used the retained 7b build packet and its stock
PostgreSQL 19.0 executable. The reference image, archive and both build
digests matched the original journal. Each cell ran on a different fresh
cluster on the original controller. Each member had a server restart,
one excluded warmup and 64 prepared scans. Nothing was retried.

Each entry shows the first and second summed executor times in microseconds
and the absolute difference as a percentage of the first. Compare only
within a pair. No candidate was measured.

| Method | KiB | Pair 1 | Pair 2 | Pair 3 | Within 5% |
|---|---:|---|---|---|---:|
| sync | 8 | 80,207 / 75,857 · 5.42% | 79,226 / 76,057 · 4.00% | 77,414 / 84,171 · 8.73% | 1/3 |
| sync | 128 | 87,171 / 77,743 · 10.82% | 79,222 / 78,034 · 1.50% | 77,415 / 81,529 · 5.31% | 1/3 |
| worker | 8 | 123,903 / 121,087 · 2.27% | 128,871 / 122,620 · 4.85% | 123,018 / 121,690 · 1.08% | 3/3 |
| worker | 128 | 132,057 / 124,880 · 5.43% | 127,955 / 124,096 · 3.02% | 124,746 / 128,319 · 2.86% | 2/3 |

All 24 members returned 8,750,175,000. Each measured 755 shared reads and
13,453 hits. Two offline evaluations reproduced the original output byte
for byte. A separate calculation using decimal execution times from the
raw plans matched all 24 sums, work totals and twelve decisions.

## Why extending the window did not solve the problem

A **post-study** inspection found the same read profile in every member.
The first eight measured scans read 190, 158, 126, 94, 72, 57, 45 and 13
blocks. Each of the remaining 56 scans hit all 222 blocks in shared
buffers. No further executor reads reached the path of interest. That
means 87.5% of the measured scans added time without exercising range
capture. This observation does not identify the cause of the noise.

Do not infer an observer improvement from a longer window or compare
these sums to the [original eight-scan results](observer-results.md#paired-cost).
Before another timing study, register a workload with sustained reads,
a per-scan exposure check and an explicit stock stability rule. One
option is to aggregate independent cold members with restart costs
excluded. Changing the fixture or working set needs a new baseline.

## Reproduce

Use the original reviewed [7b packet and journal](observer-results.md)
on the original controller. The archive contains executable code.
Start from a clean checkout, with the pinned image already present.
Choose a fresh output directory. Only the first command starts Docker.
Never repeat a completed measurement to replace a noisy pair.

```sh
python -m lab.quiet runs/quiet runs/journal --run runs/observer.tar
python -m lab.quiet runs/quiet runs/journal
```

For the secondary read check, use the same private journal paths.
This prints only the profile counts and per-scan reads.

```python
from collections import Counter
from pathlib import Path
from lab import observer, observer_events

profiles = Counter()
for method, width in observer.CELLS:
    files = observer.files(Path("runs/quiet") / f"{method}-{width}")
    for pair in range(3):
        for side in range(2):
            scans, _ = observer_events.explain(files[f"time-{pair}-{side}.sql"], "scan")
            profiles[tuple(row[0] for row in scans[1:])] += 1
print(profiles)
```
