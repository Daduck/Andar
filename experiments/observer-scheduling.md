# 7b.2 · Guest scheduling diagnostic

The [guarded control](observer-activity.md#result) cleared all 144 host
checks but five identical-build pairs still varied by more than 5%.
Do slower members spend longer runnable on the guest CPU queue, or
does the guest charge more CPU time for the same scan workload?

## Protocol before measurement

Use the [guarded schedule](observer-activity.md#fixed-schedule) once in
a fresh boot with the same packet, 16 MiB buffer pool, original stock
server, one million rows and all 24 pairs. Keep the four cells in order,
two CPUs and 512 MiB per container, 900 seconds and 128 MiB of records
per cell. Require same-boot untimed width qualification, independent
host receipts, the original read profiles and two offline replays.
Use a separate ARM64 host to recompute the results. Keep every failure.
No retry of a measured pair or candidate run. This diagnostic adds
instrumentation and cannot qualify the cost study even if all pairs pass.

First check counter availability on an isolated stock server. Do not
change kernel settings. Check for actual counter movement. Treat a
queue counter that never advances across the study as inconclusive.
Use two snapshots per member, after the warmup and before the final
answer. Include all 32 measured scans, client gaps and any fixture
evictions in the interval. Keep the existing SQL execution sum separate.
Reject missing snapshots, changed process identities, incomplete worker
coverage and decreasing counters. Discard no outlier.

Read [per-task scheduler counters](https://docs.kernel.org/scheduler/sched-stats.html)
for backend and I/O workers. Report CPU time and runnable queue time
separately. Workers can run concurrently with the backend. Never add
their times to backend elapsed time or call the remainder disk latency.
Check the [container CPU counters](https://docs.kernel.org/admin-guide/cgroup-v2.html)
for quota throttling. Guest counters cannot identify host descheduling
of a virtual CPU or the reason for a sleep.

For each pair exceeding the original 5% SQL threshold, subtract the
faster member from the slower one. Count how often the backend queue
delta reaches at least half the SQL gap. Test the same condition for
backend CPU separately. The queue hypothesis predicts a majority
among failures. A tie, no failures or unavailable counters give no
positive finding. Show individual deltas, the full denominator and
worker activity. These are associations across different intervals,
not an additive decomposition or proof of cause.
