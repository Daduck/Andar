# 7c.3 - Independent forwarding confirmation

## Registration

Hypothesis: forwarding metadata with the validated [B restart
schedule](quiet-window.md#validation) meets the original SQL budget
in all eight cases. B qualified only for stock sync-8. Recheck
every control, including worker mode and the larger read limit.

Use the [four-unit procedure](forward-units.md#registration) with
new study identity `forward-units-v2`. Bind the six-boot report
digest, schedule and accepted window digest in every unit. Pin
one clean revision. Retain the same dedicated host, guest, image,
binary packet, relay, split placement, concurrency 16, 16 MiB
shared buffers, one million synthetic rows and fixed SQL oracle.
Keep two CPUs, 512 MiB, 900 s and 128 MiB output per cell.

Require a fresh [600-second preflight](quiet-window.md) with the
VM off and ten minutes of household inactivity. Verify independently.
Repeat after any interruption, refusal or lost reservation. Check
capacity, inactivity and competing jobs before every launch. Keep
the supervisor and observed VM checks throughout. Retain load,
frequency, activity, probe and shutdown evidence. A deferral
before launch consumes no measurement. One fresh boot per unit
in the order sync-8, sync-128, worker-8, worker-128.

Repeat all prerequisite, reference and fault checks per unit.
Keep stream then cold, stock pair then five alternating comparisons,
one warmup and 32 timed scans each. Pause after opening admission
and before each measured member's server start, whether stock or
forwarding. Require 2,000,000 to 2,999,999 microseconds separately
from SQL. Keep admission before and after the SQL block.
Record every pair and split scans 1-8 from 9-32. No live page hook.

Keep the first complete result for every unit regardless of cost.
Allow one replacement only after documented external refusal with
no completed report. No selective retries. Stop qualification on a
second refusal, missing evidence, resource violation or disagreement.
Check exit, checksums and shutdown. Require both guest replays,
independent recount and identical full controller and ARM64 evaluations.

Apply the [unchanged decision](forward-units.md#decision). Require
96 members, 3,072 queries, 1,280 instrumented scans, 288 receipts,
correct answers, identical work and zero outstanding acknowledgements.
In each case require stock drift at most 5%, median saving at least
-5% and lower quartile at least -10%. Report all eight, including
negative or inconclusive results. Only a separate architecture
decision after all eight pass may authorize isolated live comparison.

## Capture and replay

Follow the [unit instructions](forward-units.md#capture-and-replay).
Add `--window-sha256 "$digest"` to every `lab.range_cost` command,
using the independently verified SHA-256 of the current window.
Use the [observed VM procedure](quiet-window.md#capture-and-replay)
with the current unit instead of sync-8. Preserve `probe.log`,
`window.log`, `host.log.load` and `host.log.mhz` next to `host.log`
in every attempt. Use the same independent checker. On each reviewer
run the following from the pinned checkout with the frozen reader built.

```sh
python -m lab.forward_units runs/matrix --idle-minutes 10
```

Omitting the flag selects historical v1 evidence. A mixture fails.

## Physical result

At `cdcf7d2` on 2027-01-02 all four units completed on distinct
boots of the same isolated x86 guest. The new 600.071 s admission
window passed with 3,505 samples, 183 ms maximum gap, 5.322% peak
interval CPU and 19,188 MiB minimum available memory. Two reviewers
agreed on window SHA-256
`a7de185523584762fd34cc0640c9a47ddb3b291e0158fceee0a6a0baf4538ebb`.
There was no replacement, refusal or dropped unit. All four
supervisors exited successfully and the VM shut down each time.

| Unit | Attempts | Host samples | Max gap ms | Peak SQL interval CPU % | Min free MiB | Observer % of core | Starts / exits |
|---|---:|---:|---:|---:|---:|---:|---:|
| sync-8 | 1 | 633 | 204 | 13 | 15880 | 7.97 | 63 / 63 |
| sync-128 | 1 | 602 | 211 | 15 | 15951 | 8.09 | 54 / 53 |
| worker-8 | 1 | 735 | 207 | 21 | 15944 | 8.03 | 49 / 49 |
| worker-128 | 1 | 944 | 210 | 16 | 15993 | 7.98 | 81 / 78 |

Samples include opening points. The end receipt measures the SQL
interval. Short opening samples reached 60% over 23 ms on sync-8
and 50% over 28 ms on worker-128. The registered 40% gate applies
to the SQL interval. No observed competitor or household activity
was admitted. Physical disk rates were unavailable. All 96 pauses
were between 2,001,029 and 2,001,517 microseconds.

The 96 members, 3,072 queries and 288 activity receipts matched.
All answers and page profiles passed. Both guest replays agreed
with each capture and the independent checker reproduced the costs.
Windows x86-64 and macOS ARM64 reproduced the full report including
its terminal LF, SHA-256
`54d20fbe49adeb33c4a8cd74a8b7be12c10aaca25285a9e044e4402bbd1a6d47`.

### SQL decision

**All eight comparisons passed.** Positive change means less SQL
time with forwarding. Show percent changes in capture order, then
the inclusive quartiles. Decisions use the original unrounded values.

| Unit | Profile | Control drift % | Five changes % | Q1, median, Q3 % | Verdict |
|---|---|---:|---|---|---|
| sync-8 | stream | 0.89 | -0.79, -10.37, -1.48, -1.66, -4.89 | -4.89, -1.66, -1.48 | within budget |
| sync-8 | cold | 0.19 | -3.33, -2.94, -4.54, -1.71, -2.99 | -3.33, -2.99, -2.94 | within budget |
| sync-128 | stream | 1.98 | -7.25, -1.94, -1.28, -1.40, -3.60 | -3.60, -1.94, -1.40 | within budget |
| sync-128 | cold | 0.48 | +0.03, -1.28, -1.98, +0.11, -0.26 | -1.28, -0.26, +0.03 | within budget |
| worker-8 | stream | 1.26 | +0.77, +5.50, +2.39, +4.68, +2.76 | +2.39, +2.76, +4.68 | within budget |
| worker-8 | cold | 0.06 | +6.84, +10.83, +0.02, +0.13, +6.17 | +0.13, +6.17, +6.84 | within budget |
| worker-128 | stream | 1.21 | -0.82, -2.18, -1.63, -1.27, -5.03 | -2.18, -1.63, -1.27 | within budget |
| worker-128 | cold | 0.74 | -2.01, -1.52, -2.40, -3.65, -0.71 | -2.40, -2.01, -1.52 | within budget |

Six medians were negative. One sync-8 stream pair lost 10.37%.
The worker-8 cold median saved 6.17% but individual savings ranged
from 0.02% to 10.83%. PostgreSQL served every page. These are costs
of the metadata experiment, with no evidence of a faster storage
engine. The original 7c.1 result remains inconclusive.

### Control differences

Milliseconds, second stock member minus first. Split SQL time after
eight scans. Queue is total run queue delay over measured tasks.
The two groups can move in opposite directions, notably in the
worker-8 cold control. Dropping the first group changes the estimate.

| Unit | Profile | SQL | 1-8 | 9-32 | Backend CPU | Worker CPU | Queue |
|---|---|---:|---:|---:|---:|---:|---:|
| sync-8 | stream | -14.15 | +5.14 | -19.29 | -14.63 | +0.00 | +2.19 |
| sync-8 | cold | -3.12 | -0.65 | -2.47 | -2.83 | +0.00 | +0.03 |
| sync-128 | stream | -28.51 | -3.28 | -25.22 | -28.57 | +0.00 | -0.15 |
| sync-128 | cold | -6.95 | -15.13 | +8.17 | -6.87 | +0.00 | -0.02 |
| worker-8 | stream | +28.54 | -6.25 | +34.79 | +28.87 | -3.22 | -1.36 |
| worker-8 | cold | -1.45 | -24.49 | +23.03 | -2.13 | -2.06 | -3.00 |
| worker-128 | stream | +42.61 | +6.61 | +36.00 | +37.56 | +8.09 | -4.52 |
| worker-128 | cold | +28.26 | -0.98 | +29.24 | -4.35 | +15.22 | -0.40 |

### Forwarding differences and absolute process costs

Independent medians of five paired differences in ms, forwarded
minus stock. Relay and peer columns give absolute median CPU ms
over the forwarded process lifetime, including startup and drain.
Births and throttled microseconds count all members in each row.

| Unit | Profile | SQL | 1-8 | 9-32 | Backend CPU | Worker CPU | Queue | Relay | Peer | Births | Throttled us |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| sync-8 | stream | +26.08 | +8.78 | +24.96 | +25.97 | +0.00 | +0.02 | 73.52 | 38.63 | 0 | 0 |
| sync-8 | cold | +48.50 | +17.05 | +31.63 | +47.67 | +0.00 | +1.83 | 68.48 | 31.66 | 0 | 0 |
| sync-128 | stream | +27.64 | +10.75 | +21.66 | +28.43 | +0.00 | +0.56 | 56.22 | 24.84 | 0 | 0 |
| sync-128 | cold | +3.82 | +1.09 | +1.43 | +3.75 | +0.00 | +1.57 | 58.86 | 28.97 | 0 | 0 |
| worker-8 | stream | -63.27 | -24.12 | -48.37 | -89.34 | +24.18 | +148.30 | 83.10 | 42.73 | 0 | 0 |
| worker-8 | cold | -153.66 | -22.08 | -118.06 | -174.80 | +7.70 | +172.41 | 75.03 | 28.27 | 0 | 0 |
| worker-128 | stream | +57.59 | +15.89 | +45.06 | +25.58 | +20.44 | +6.16 | 122.38 | 63.26 | 0 | 0 |
| worker-128 | cold | +77.16 | +19.87 | +55.01 | +22.10 | +38.45 | +4.31 | 121.17 | 60.33 | 0 | 0 |

The worker-8 cold median combined lower backend CPU with more
worker CPU and 172.41 ms more aggregate queue delay. Scheduling
and CPU intervals overlap. Their medians cannot be added to infer
wall-clock savings or a cause.

### Transport

Every instrumented scan had live progress, 160 per row and 1,280
total. The peer echoed 7,547,500 records in 77,351 batches,
483,040,000 bytes in each direction. All rows had zero pending
at finish. Peak is queued records. Copy and echo are totals over
five members. Residence and longest echo are maxima. All times
are milliseconds and can overlap SQL.

| Unit | Profile | Records | Batches | Peak | Residence | Copy | Echo | Longest echo | Pending |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sync-8 | stream | 1325165 | 6774 | 398 | 2.64 | 3.13 | 467.28 | 1.52 | 0 |
| sync-8 | cold | 1504365 | 7759 | 472 | 3.57 | 3.58 | 408.92 | 2.45 | 0 |
| sync-128 | stream | 442295 | 5835 | 235 | 2.50 | 1.46 | 335.84 | 1.12 | 0 |
| sync-128 | cold | 501925 | 6484 | 242 | 3.04 | 1.76 | 410.91 | 1.95 | 0 |
| worker-8 | stream | 1325165 | 9213 | 485 | 3.96 | 3.75 | 742.03 | 2.90 | 0 |
| worker-8 | cold | 1504365 | 10648 | 563 | 4.02 | 5.00 | 556.58 | 2.99 | 0 |
| worker-128 | stream | 442295 | 14565 | 48 | 2.37 | 2.38 | 703.93 | 0.69 | 0 |
| worker-128 | cold | 501925 | 16073 | 59 | 4.06 | 2.63 | 674.48 | 2.97 | 0 |
