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
