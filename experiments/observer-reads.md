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
