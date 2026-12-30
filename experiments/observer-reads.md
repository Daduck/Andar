# 7b.2 · Read calls, scheduling and CPU

## Counter preflight

The [balanced study](observer-limits.md#result) matched page counts
but measured completions only on a separate instrumented server.
Can per-process counters show whether stock PostgreSQL actually makes
fewer calls and undergoes fewer context switches for the same pages?

In the existing isolated guest, use one disposable stock worker-mode
fixture of 600,000 rows, one warmup, 32 untimed sums, five fenced
snapshots, two CPUs, 512 MiB and 90 seconds. Require the exact answer
and advancing read-call, returned-byte and context-switch counts
across the tracked processes. Keep the existing identity, lifetime
and CPU checks. Do not change privileges or kernel settings.

Record [Linux process I/O](https://man7.org/linux/man-pages/man5/proc_pid_io.5.html)
fields `syscr` and `rchar`, and the two context switch counts from
[process status](https://man7.org/linux/man-pages/man5/proc_pid_status.5.html).
Read-like calls can include unrelated work and waited-for children.
Returned bytes do not measure storage-device traffic. The counters
are sampled in sequence and may include client pauses or evictions.
Never assign a system call or context switch to an individual query
from these snapshots.

The 676492d preflight passed. Both readers reconstructed 6,243
backend and 13,998 worker read calls, 1,145,856 and 171,158,400
returned bytes, and 6,231 and 6,999 voluntary switches respectively.
This illustrates why process calls cannot be equated to page reads.

## Before the stock comparison

**Hypothesis.** Combining the same pages into fewer completions
reduces per-request work and coordination. If so, expect fewer
read-like calls, fewer voluntary switches and less scheduled CPU
together. A larger configured limit that leaves the request mix
unchanged should not consistently reproduce that pattern.

Use the reviewed PostgreSQL 19 packet on one fresh x86-64 guest.
Repeat the worker preflight. At 16 MiB shared buffers, measure
worker-mode completion histograms at 8, 16, 24 and 128 KiB with
the instrumented binary. Require the exact answer, replay, independent
event recount, matching per-scan page counts and at least half the
pages in combined operations on every scan above 8 KiB. Stop before
stock capture unless both profiles show fewer completions at each
of the first two steps and identical nonzero histograms for 24 and
128 KiB. Keep setup failures. Do not select different steps after
seeing the stock results.

Use the [fenced checks and isolation](observer-limits.md#before-capture).
One million rows, one excluded warmup, 32 untimed scans per member,
new server each time, 512 MiB and two CPUs per container. Allow
900 seconds and 128 MiB of output per cell. Use four instrumented
cells and four stock cells. Within each stock cell run stream then
cold. In each profile traverse adjacent limits in ascending order
(8/16, 16/24, 24/128) in cells 1 and 3. Reverse both pair order and
member order in cells 2 and 4. Keep all 24 pairs, 144 host receipts,
240 boundaries and 1,536 matched stock scans. No measured retries,
SQL timings or default changes.

**Decision.** Compare the larger limit with the smaller one. Sum
the backend and tracked I/O workers within each member. Require at
least 5% fewer read calls, 5% fewer voluntary switches and 5% less
scheduled CPU simultaneously, with positive baselines. This margin
is a diagnostic threshold, not a significance test. Require this
in at least three of four pairs per profile for each step with fewer
completions, and at most one of four per profile for the unchanged
step. Otherwise retain a negative or inconclusive result. Report
each signal separately, kernel and user time, returned bytes,
involuntary switches and worker growth. Check worker and backend
contributions separately. Do not turn correlation into a cost per
system call. Require two byte-identical guest replays, independent
endpoint recount and ARM64 verification. Keep phase 7c blocked.

## Reproduce

Follow the [supervised guest setup](observer-activity.md#capture-and-replay)
with the reviewed packet, a clean checkout, new local directories
and no other workload. Preserve the guest log and raw archive on
every exit. Keep all steps on the same boot through capture.

```sh
python3 -m lab.cpu_modes worker runs/probe runs/capture --fenced --reads --run runs/binary-build/binary.tar > runs/probe.json
python3 -m lab.exposure read-widths runs/million runs/capture --run runs/binary-build/binary.tar > runs/width.json
python3 bench/observer/check_widths.py runs/million runs/width.json
python3 -m lab.exposure read-widths runs/million runs/capture > runs/width-copy.json
cmp runs/width.json runs/width-copy.json
```

Reserve stdout for the duplex host checks in the next command. It
revalidates the reference and the actual completion mix before
launching any stock member.

```sh
python3 -m lab.limits --reads runs/stock runs/capture runs/million runs/probe --run runs/binary-build/binary.tar
```

Preserve the independent host transcript as `runs/host.log`. Repeat
the first replay below twice. Compare both reports to each other
and to `runs/stock/pending.json` allowing its missing final newline.
Use the independent recount on the raw files. Repeat verification on
ARM64 using the original raw archive and external transcript.

```sh
python3 -m lab.limits --reads runs/stock runs/capture runs/million runs/probe --host-log runs/host.log > runs/review.json
python3 -m bench.observer.check_limits runs/stock runs/review.json runs/width.json runs/probe runs/host.log > runs/check.json
```

The regular reader sums four groups. The independent reader
subtracts process endpoints, counting a newly observed worker's
last reading once. Both reject changed identities, decreasing
counters and ambiguous starts. A stock member must match every
page count at its actual limit. Never combine CPU measurements
across machines or substitute this study for SQL timing.

## Result

At concurrency 16, fewer completions in the reference coincided with
fewer read-like calls, fewer voluntary context switches and less CPU
in all 16 corresponding stock pairs. The eight controls all moved in
the opposite direction. **Request count alone cannot explain the
pattern.** Increasing the limit from 24 to 128 KiB raised median
scheduled CPU by 31.32% despite identical reference read sizes.

Capture `b6df95c` passed the worker preflight and all six registered
group checks. The instrumented server completed 577,174 requests
covering 1,065,216 pages in 256 scans. Every stock member matched
the per-scan page counts, totalling 124,704 stream or 141,600 cold
pages per 32 scans. The 1,536 stock scans had 144 host receipts,
955 activity samples (maximum gap 209 ms), 240 boundaries, 15
new workers and no recorded throttles.

Each row gives the median of four paired percentage changes, higher
limit relative to lower. Calls, voluntary switches, scheduled CPU,
ticks and returned bytes sum the backend and tracked I/O workers.
The last column counts pairs meeting all three 5% thresholds.

| Profile | KiB | Calls | Voluntary | CPU | Kernel ticks | User ticks | Bytes | Joint |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| Stream | 8 → 16 | −49.07 | −48.10 | −33.94 | −44.89 | −21.33 | −0.69 | 4/4 |
| Cold | 8 → 16 | −50.20 | −50.41 | −36.66 | −46.06 | −23.06 | −0.75 | 4/4 |
| Stream | 16 → 24 | −27.28 | −20.93 | −10.52 | −16.13 | −6.35 | −0.15 | 4/4 |
| Cold | 16 → 24 | −26.64 | −19.64 | −12.84 | −17.02 | −9.48 | −0.15 | 4/4 |
| Stream | 24 → 128 | +39.54 | +74.16 | +30.41 | +59.81 | +7.51 | +0.44 | 0/4 |
| Cold | 24 → 128 | +38.96 | +72.73 | +31.92 | +57.72 | +11.81 | +0.43 | 0/4 |

Across the 16 pairs with fewer reference completions, median calls
fell 38.10%, voluntary switches 34.47% and CPU 23.76%. Worker calls
fell 40.47% and worker CPU 23.21%. Backend calls **rose** 489.51%
from a small base while backend CPU fell 23.11%. Combining work
apparently changed which process carried it. Returned bytes fell
only 0.42% across both roles.

At 128 versus 24 KiB the backend recorded 555.49% more voluntary
switches and 18.36% more CPU. Worker calls increased just 0.25% and
worker switches 0.48%, yet worker CPU rose 63.94% and worker kernel
ticks rose 95.83%. There were no new workers in these eight pairs.
A simple fixed cost per read call is a poor model of these data.

### Exploratory checks

After seeing the control, we counted each begin record appended
while an earlier request was still open. In each scan we hashed the
ordered sequence of starting heap blocks and requested lengths
(two little-endian 32-bit integers per begin). The hashes matched
between 24 and 128 KiB on all 64 corresponding scans. Both had
88,843 starts, yet only 24 KiB showed overlap. These are recorded
lifetimes on a separate instrumented server. They cannot establish
the device queue depth, stock execution order or cause of a wait.

| Limit KiB | Stream starts | Already open | Cold starts | Already open | Peak open |
|---:|---:|---:|---:|---:|---:|
| 8 | 124,704 | 61,634 | 141,600 | 70,688 | 8 |
| 16 | 62,368 | 16,023 | 70,816 | 20,462 | 4 |
| 24 | 41,611 | 5,545 | 47,232 | 8,213 | 2 |
| 128 | 41,611 | 0 | 47,232 | 0 | 1 |

The first eight scans do not account for the entire CPU effect.
Five new workers appeared in scans 1–8 and ten in scans 9–32.
Seven appeared at 8 KiB and eight at 16 KiB. Count each first
lifetime reading once in the group where the worker first appeared.
All 16 pairs with fewer completions met the joint threshold in both
windows. Median changes below pool the eight pairs at each step.
Involuntary switches are raw totals at the lower and higher limit.
The spike at 128 KiB was concentrated in the first window. CPU
still rose in all eight controls in the later window.

| KiB | CPU 1–8 | CPU 9–32 | Involuntary 1–8 | Involuntary 9–32 |
|---|---:|---:|---:|---:|
| 8 → 16 | −35.86% | −34.70% | 1,001 → 79 | 167 → 299 |
| 16 → 24 | −11.27% | −11.31% | 71 → 1,003 | 525 → 169 |
| 24 → 128 | +32.85% | +31.76% | 83 → 6,853 | 97 → 62 |

One hypothesis is that waiting to combine reads changes when the
backend hands work to a worker. PostgreSQL considers how far a
pending read could grow before issuing it. The concurrency setting
also affects the pin budget. See the [PostgreSQL 19 read stream
implementation](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/aio/read_stream.c#L580-L619)
and [buffer limits](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/aio/read_stream.c#L753-L807).

### Verification

After raw replay, run the two exploratory checks added in `22a56fc`
and `2a0b7c0`. Use the original reference journal and verified reports.

```sh
python3 bench/observer/check_widths.py runs/million runs/width.json --overlap > runs/overlap.json
python3 -m lab.read_windows runs/review.json runs/width.json > runs/windows.json
```

Two guest replays agreed with the provisional result. ARM64 replay
matched the four primary reports and host log byte for byte. Its
independent recount rejected altered width, call count, decision and
truncated host evidence. Two machines reproduced the overlap report,
a third checked sequences and counts with a separate decoder, and ARM64
also matched the window summary. SHA-256 includes the final LF.

| Report | SHA-256 |
|---|---|
| Preflight | `08462163aac8bb31deca6e184f3d8de6ed18534e2b0b8d4642e68ca1e8faa8ac` |
| Width | `c103ccdf5b27cd231b87125be0e9e1c6fa24857a1e781ba31232d27d9f55c6e9` |
| Stock | `973fdadc42dffbeea70b54d36be9bfa8049389c57e0837381d663aec428dd1b4` |
| Independent | `fa219530bedc0ba2dcf3f6c4bbf1c56e8fcc1feda55b63a3ce49e550e293fe1f` |
| Overlap | `8198bac46f00cbf6b2343d32091e3cb46bcaf952be813d1227ab71baa4435bb5` |
| Windows | `017f10c94b360f769242de1adf565842bee3536317d75440406a49b4d7c98321` |

## Single-I/O control

The first four-width run at concurrency 16 showed a median 31.32%
CPU increase from 24 to 128 KiB. The instrumented server completed
the same ordered ranges, but only 24 KiB had overlapping requests.
Can reducing `effective_io_concurrency` to 1 remove that difference
in overlap and shrink the CPU gap?

Repeat the entire registered matrix above on one new guest boot,
including the unchanged counter preflight, workload, limits, orders,
host checks, two guest replays, independent recount and ARM64 replay.
Change only the concurrency setting in the reference and stock matrix.
Keep one attempt and all failures. Before stock capture, additionally
require that each 24 and 128 KiB reference scan has peak outstanding
count one, no overlapping starts, and the same ordered ranges at both
limits. Retain the original histogram and answer gates.

Primary comparison within the new boot only, 128 vs 24 KiB.
Predict absolute median paired changes below 10% for each of total
scheduled CPU, read calls and voluntary switches in each profile.
Use unrounded medians of four pairs per profile. Require all six
checks. Retain the original joint rule as a secondary diagnostic.
Show early and later groups and both process roles. Missing gates
make this control inconclusive. The intervention also changes
read-ahead and buffer management. Even a pass cannot isolate the
cost of one wakeup or qualify SQL timing.

### Replay the control

Use a fresh root and the [same supervision and preflight](#reproduce).
Substitute `serial-widths` for `read-widths` in both reference commands
and `--serial` for `--reads` in **only** the `lab.limits` commands.
The stock command checks the serial reference gate on capture and
replay. Keep the two guest replays, independent recount, provisional
report comparison and external transcript. After verification run

```sh
python3 bench/observer/check_widths.py runs/million runs/width.json --overlap > runs/overlap.json
python3 -m lab.read_windows runs/review.json runs/width.json --control runs/stock > runs/decision.json
```

The `control` object holds the six primary checks. The `supported`
field in the stock report refers to the original joint rule. The
window analysis consumes verified reports and cannot validate the
raw capture by itself.
