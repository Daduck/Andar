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

## Capture and replay

Use the [supervised host channel](observer-activity.md#capture-and-replay)
and a fresh journal. Keep the two-second reply deadline. Before the
width check, test the counters on a disposable worker server with
600,000 synthetic rows, two scans, 512 MiB and a 90-second limit.
Keep the raw output. Stop if backend queue movement is unconfirmed.
This probe has no SQL timing or qualification result.

```sh
python3 -m lab.scheduler runs/preflight runs/capture --run runs/binary-build/binary.tar
```

Run the million-row width check on the same boot. For this diagnostic
substitute the following command inside the supervised child.

```sh
python3 -m lab.exposure scheduler runs/stock runs/capture --width-journal runs/million --run runs/binary-build/binary.tar
```

The client sends its backend PID to the snapshot script through the
session environment. The script runs twice in the private PID namespace.
It reads the parent PID and start tick from the process table and
selects the stock server's I/O worker titles. Match the same backend
and workers across both snapshots. The worker setting permits two
to eight workers on the tested build. An idle worker is valid when
another worker ran. Reject a worker block with no worker CPU time.
The sync configuration must have no I/O workers.

The first snapshot precedes the first measured eviction, if any.
The second precedes the final answer. The guest uptime clock has
10 ms resolution. Use it as a sanity check against SQL time.
The container counters include the client and collection processes.
An unchanged worker set at the two boundaries cannot detect tasks
that started and exited entirely within the interval.

Copy the independent host transcript to the offline review tree.
Repeat the replay twice and compare both outputs with the provisional
report, allowing only the terminal newline to differ. Check the
width report and the scheduler report independently.

```sh
python3 -m lab.activity runs/stock runs/host.log
python3 -m lab.exposure scheduler runs/stock runs/capture --width-journal runs/million --host-log runs/host.log > runs/replay-a.json
python3 -m lab.exposure scheduler runs/stock runs/capture --width-journal runs/million --host-log runs/host.log > runs/replay-b.json
python3 bench/observer/check_widths.py runs/million runs/width.json
python3 bench/observer/check_stock.py runs/stock runs/replay-a.json runs/width.json --details
```

The independent checker reads PostgreSQL times as decimal values,
recounts deltas from task identities and compares the half-gap test
using integer nanoseconds. A timing pass refers only to the 5% rule
and matching work in this diagnostic. Keep private logs, process
identities and raw snapshots out of the website.
