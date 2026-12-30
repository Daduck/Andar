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

## Rejected run

The protocol was registered at d159501. The first setup probe tried
an unavailable setting, `io_workers`. A separate probe enumerated the
settings and found `io_min_workers = 2` and `io_max_workers = 8`.
CPU and queue counters advanced for both the backend and an I/O worker.
The capture at 6de5ca2 used the same preflight payload later packaged
as `lab.scheduler` and tested separately at 6f13f95.

**The run failed the process identity gate.** Worker 8 KiB stream pair
2, second member, and cold pair 1, first member, each went from two
workers to five. Both original workers and the backend remained.
Strict replay must fail with `task change`. There is no provisional
report. Retain the error and the archive. No member was repeated.

After capture, 1ff6ec0 added a separate offline diagnosis. It accepts
only additional workers from the same parent with all initial identities
and counters intact. It keeps both incomplete worker totals null, sets
`rejected` to `worker growth` and forces `passed` to false. Use the
following commands on that archive after checking the strict failure.

```sh
python3 -m lab.exposure scheduler runs/stock runs/capture --width-journal runs/million --host-log runs/host.log --diagnose-growth > runs/rejected.json
python3 bench/observer/check_stock.py runs/stock runs/rejected.json runs/width.json --details
```

The dedicated x86-64 guest replayed the preserved archive twice at
1ff6ec0. A separate ARM64 host repeated the checks at 0d947aa. Both
reproduced the strict rejection and matched all 144 host receipts.
The SHA-256 digests of the width report, rejected report and independent
recount with details matched across hosts. No cross-host timing
comparison was made.

| Report | SHA-256 |
|---|---|
| Width | `f8e96a1f193eb26f8dcb4498455268198d3b7093c0c6dc2d08cd90d478ab93cb` |
| Rejected | `55e20593fdf5a98c1c8c82f055583fca176b6fba915126862f7c27d5d34e34ee` |
| Independent | `01694ebf08fde40c71665289056fc7cd0505220270d445370b4fe5f8ede8239b` |

### Descriptive findings

All 1,536 measured scans matched the 256-scan width reference.
All 144 host receipts matched, with 853 samples and a maximum gap
of 207 ms. No block recorded a container throttling event. All 48
backend intervals were intact. Three of 24 pairs exceeded 5%, all
at worker 128 KiB with unchanged worker identities. The median absolute
variation was 1.736%. The table shows signed changes for every pair
as a percentage of the first SQL time. Positive means the second run
took longer.

| Method | Limit KiB | Profile | Pair 1 | Pair 2 | Pair 3 |
|---|---:|---|---:|---:|---:|
| sync | 8 | stream | +0.133 | -1.700 | +3.167 |
| sync | 8 | cold | -1.772 | -0.480 | +1.331 |
| sync | 128 | stream | -2.522 | +2.712 | +1.658 |
| sync | 128 | cold | +0.377 | +1.418 | -1.833 |
| worker | 8 | stream | +1.413 | +0.463 | -0.193 |
| worker | 8 | cold | +2.751 | -1.449 | +0.653 |
| worker | 128 | stream | -21.862 | +2.715 | -9.371 |
| worker | 128 | cold | +5.405 | -4.729 | +3.400 |

For the three failures below, every difference is **slower minus
faster** in milliseconds. Worker CPU sums the I/O processes only.

| Worker 128 KiB | SQL gap | Backend CPU | Backend queue | Worker CPU |
|---|---:|---:|---:|---:|
| Stream 1 | 787.729 | +457.975 | -124.206 | +423.901 |
| Stream 3 | 329.700 | +263.948 | -41.328 | +136.423 |
| Cold 1 | 203.500 | +142.005 | -19.354 | +92.756 |

The slower backend spent **less** time runnable in the guest queue
in all three cases. Queue time met the half-gap threshold in zero of
three pairs. Backend CPU met it in three of three. These observations
do not establish why more CPU time was charged. Keep 7c blocked.

The largest absolute relative change in each failure was in the
first eight scans. This exploratory observation does not justify
dropping early scans. Before another timed study, test whether fixed
eight-scan boundaries can retain the original read profile and whether
worker creation can be tracked without changing PostgreSQL settings.
