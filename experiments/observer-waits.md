# 7b.2 · When does PostgreSQL need a read result?

## Before capture

The [single-I/O control](observer-reads.md#control-result) had matching
ordered reference ranges and no overlap. Stock CPU still rose in all
eight pairs. The old plans omit IO statistics. A disposable local
smoke test confirmed the pinned server emits them and suggested a
large difference in waits. Its two scans had different page counts.
Exclude that smoke test from all comparisons.

**Hypothesis.** With one request in flight, PostgreSQL can process
other buffers before it needs that request. At 128 versus 24 KiB,
expect less prefetch distance, more requests needing a wait when
consumed, more voluntary backend switches and higher total CPU.

Repeat the [serial matrix](observer-reads.md#single-io-control) on one
new guest boot. Retain the original packet, preflight, fresh servers,
two CPUs and 512 MiB per container, 900 seconds and 128 MiB of output
per cell. Four reference cells, four stock cells, 24 ordered pairs,
32 scans per member after warmup. No retries, SQL timing, forwarding
or setting changes. Add only IO reporting to stock EXPLAIN. Require
each stock scan's I/O count to equal the separate completion count,
its reported mean size to agree with pages per request to rounding
precision and its reported in-progress average to be one. Keep the
independent endpoint recount, host transcript, two guest replays
and ARM64 verification. Stop on lost or inconsistent evidence.

Primary comparison, 128 against 24 KiB. Within a pair sum I/O waits
and requests across scans, use the mean of the per-scan average
prefetch distances and sum scheduled CPU across backend and workers.
Require all four conditions together in at least three of four pairs
in **each** profile over scans 1–32.

* Wait fraction rises by at least 40 percentage points.
* Average prefetch distance falls by at least one buffer.
* Backend voluntary switches increase.
* Total CPU rises by at least 5%.

Report scans 1–8 and 9–32 separately and keep the other limit steps
as secondary evidence. A pass establishes association only. A wait
decision can race with completion. It cannot count actual sleeps,
wakeups or device operations. Check that distinction independently
before interpreting the mechanism.

### Independent run after an interrupted capture

The first native run at `e147fae` aborted at host receipt 114 of
144. The host reported a competing process during a stock member.
The guard records a class, so the exact process is unknown. Preserve
the entire attempt as rejected, including the first 113 clear
receipts. No pair selection, inference or reuse of measurements.
Before inspecting any CPU differences, register one independent run
of the same revision, inputs, thresholds and budgets with a new boot
and new journals. Keep the two attempts separate. If the second
capture fails, report it as inconclusive.

The second guest capture aborted on receipt 18 of 144. A runner
was active when inspected. The native guest result is **inconclusive**.
Both partial archives and host logs are retained, with no CPU claims.

### Separate desktop replication

On the Windows controller use one fresh isolated local Docker study
with the native protocol above, including the same primary rule and
same-boot reference. The desktop has other running containers.
Retain this as a separate diagnostic stratum with no raw timing or
CPU comparisons across machines. The registered guest result stays
inconclusive. No retries or pooling with partial evidence.

Use the shared Windows/WSL slot, the original receipt order and
500 ms sample gap bound. Reject new competing jobs. Identify the
controller's existing dashboard, telemetry and export processes by
command and creation time, and the slot helper by parent and command.
Limit each identified process to 50 ms CPU per sample interval and
two seconds total during supervision. Reject unknown processes in
the monitored classes, user input, missing counters or over 40%
aggregate CPU across any measured scan block. Preserve the local
supervision log. No changes to worker admission or CI.

## Separate diagnostic before capture

Use the same pinned source, compiler options and worker method
in a private diagnostic binary. Limit this to serial, single-stream
sequential scans. For each request retain its ordered heap range,
number of previously pinned buffers at submission, native wait
decision, forced synchronous flag, entry into the AIO wait path,
attempted condition-variable sleep, entry into the OS wait path
and observed removal from the wait list after a signal. Count each
kind at most once per request. A signal can arrive before a sleep.
An OS wait call can return immediately.

First qualify with two synthetic controls. Delay consumption for
the ready control and delay worker execution for the pending
control. Use an evicted heap under 200 pages, 24 KiB and one
outstanding request. Check voluntary context switches directly
around the read wait only in these controls. Require at least 90%
already completed without waiting in the first and at least 90%
with a wait, signal and voluntary switch in the second. Reject
missing rows, changed ranges or incorrect sums. Allow one disposable
512 MiB, two-CPU container for up to 120 seconds per check. Preserve
failures. Never use these delays in the comparison.

**Intervention.** Withhold the next look-ahead while previously
pinned buffers remain. Compare this with the unchanged scheduling
path in the same diagnostic binary at fixed 24 KiB, then at 128 KiB
as a specificity check. If earlier submission explains part of the
gap, expect more waits, more signaled requests and higher CPU when
withholding look-ahead at 24 KiB. At 128 KiB we expect little change.
Do not compare raw costs with stock or across hosts.

Use the million-row fixture and the same two profiles, shared buffers,
orders, snapshot fences, preflight, host admission and budgets as
the native run. One new guest boot. Four cells, three pairs per
profile per cell. Compare normal 24 with normal 128, normal 24 with
held 24, and normal 128 with held 128. Reverse pair and member order
in cells two and four. Require every scan to match the separately
verified ordered reference and page counts. Exclude one warmup, keep
all 32 scans, report early and later groups. Require an independent
recount, matching replays and ARM64 verification.

In each profile require three of four held-24 pairs to reduce the
fraction submitted with earlier buffers by at least 40 percentage
points, increase wait and signal fractions by at least 40 points
each and increase total scheduled CPU by at least 5%, together.
For held 128 require absolute median changes below 10 points in
wait and signal fractions and below 10% in CPU in both profiles.
Keep the normal comparison as a direction check. A failed
specificity test limits interpretation even if held 24 passes.

## Reproduce

Use the [supervised serial setup](observer-reads.md#replay-the-control)
with new private roots, the same pinned A1 reference packet, a clean
checkout and the independent host transcript. Keep the 600,000-row
worker preflight and the `serial-widths` reference on the same guest
boot as each run. Keep both untimed and only use the synthetic,
disposable container. The two studies have distinct roots. Neither
uses the result of the other to select pairs.

### Native counters

Use `--waits` instead of `--serial` in the capture and replay
commands for `lab.limits`. The stage requires
[EXPLAIN IO](https://www.postgresql.org/docs/19/sql-explain.html)
with ANALYZE enabled, node timing and summary disabled. After two
replays match each other and the provisional report, run

```sh
python3 -m bench.observer.check_limits runs/stock runs/review.json runs/width.json runs/probe runs/host.log > runs/check.json
python3 -m lab.waits runs/review.json runs/width.json > runs/waits.json
```

The `matches` counts and `supported` field in **waits.json** refer to
the new hypothesis. The stock summary still reports the earlier
three-counter rule. Distance is in thousandths of a buffer. Divide a
window's distance by 1,000 and its scan count to get the mean.

### Wait-path diagnostic

Build in a new Linux directory with the [existing compiler and
source requirements](observer-binary.md#reproduce). Use the same
verified PostgreSQL archive under its original PostgreSQL License.
The patch checks every changed source file by SHA-256. It builds
an additional executable inside a private packet. It makes no
installation on the host. Never run this binary as a database
service. Its process-local counters assume a single instrumented
scan, one outstanding request and at most 4,500 requests per scan.

```sh
bash bench/observer/build.sh runs/postgresql-19.0.tar.bz2 runs/demand-build --waits
```

Verify the packet before transferring it. For the new guest boot,
repeat the original preflight and serial reference using the original
A1 packet. Calibrate the new binary from this checkout. Only the
following diagnostic capture uses the new packet. Reserve stdout
for the existing supervised host exchange during capture.

```sh
python3 -m lab.wait_trace runs/calibration --run runs/demand-build/waits.tar > runs/calibration.json
python3 -m lab.limits --demand runs/calibration runs/stock runs/capture runs/million runs/probe --run runs/demand-build/waits.tar
```

Replay the diagnostic twice with its own external transcript,
compare both reports with the provisional result and repeat on
ARM64 from the raw archive. The reference recount and the diagnostic
reader hash the ordered starting block and length in the same format.

```sh
python3 -m lab.wait_trace runs/calibration > runs/recheck.json
cmp runs/calibration.json runs/recheck.json
python3 bench/observer/check_widths.py runs/million runs/width.json --overlap > runs/overlap.json
python3 -m lab.limits --demand runs/calibration runs/stock runs/capture runs/million runs/probe --host-log runs/host.log > runs/review.json
python3 -m bench.observer.check_demand runs/stock runs/review.json runs/width.json runs/overlap.json runs/host.log > runs/check.json
```

### What the counters cover

In the [read stream](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/aio/read_stream.c),
the backend may reach a buffer after its request has completed. It
can then consume the result immediately. For pending reads the
[buffer manager](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/buffer/bufmgr.c)
may call the AIO wait path. Completion can race with the next check.
The [condition variable](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/lmgr/condition_variable.c)
can also observe a signal before an OS wait blocks.

Each diagnostic row stores block, length, the number of earlier
pinned buffers at issue and a bit mask. Repeated entries into a path
within a request count once. The capture counts neither elapsed wait
time nor the exact number of wakeups.

| Bit value | Meaning |
|---:|---|
| 1 | WaitReadBuffers returned true, including any partial-read retry |
| 2 | Synchronous flag, counted as a wait by the stream even if already done |
| 4 | Entered the AIO wait call |
| 8 | Tried a latch wait for AIO completion |
| 16 | Reached the OS wait function for AIO completion |
| 32 | Observed removal from the condition-variable wait list after a signal |
| 64 | Voluntary switch during WaitReadBuffers, calibration and separate switch probe only |

The first local calibration had 87 extra shared hits on the first
scan. It failed the evicted-heap check. The revised setup freezes
and checkpoints the synthetic table before both controls. With the
same 91 pages and 32 ordered reads, delaying consumption yielded
32 immediate results. Delaying the worker yielded 32 requests with
the AIO, signal and switch flags. Both delays are 5 ms, only in
the controls. The ARM64 verifier reproduced both the rejection and
the accepted calibration.

## Switch probe · registered separately

The desktop replication stopped at receipt 6 of 144. A block reached
48% host CPU against the 40% limit. Reject the attempt. The first
diagnostic guest also failed. All 36 first-cell receipts were clear,
but the task sampler expected a process named postgres and missed
the diagnostic executable. Reject that archive. Verify the executable,
repeat the census in calibration and require all five snapshots in
each diagnostic member before starting another. Use a fresh guest
and the unchanged decision rule for this corrected implementation.

Can the delay-free path itself show voluntary scheduling changes?
Use a separate desktop development probe. Expect more requests with
a voluntary switch inside WaitReadBuffers at normal 128 than at
normal 24 and at deferred 24 than at normal 24. Inspect deferred 128
as a control. Report both orders, scans 1–8 and 9–32. Split requests
by whether earlier buffers remained at issue. Check native waits
with the stock server and compare the direction with and without
switch sampling on the diagnostic server. Expect higher wait fractions
at normal 128 in both orders. Retain all outcomes.

Use two reverse orders of ten fresh servers. At each width run stock,
normal and deferred, the latter two both with and without getrusage.
One frozen million-row heap, one warmup, 32 scans after shared-buffer
eviction each, 16 MiB shared buffers, one outstanding worker request.
Require 4,425 pages, correct sums and the same request counts as the
previous serial reference. Require exact ordered range agreement for
all diagnostic scans. Run the delayed controls first. Allow one
isolated two-CPU 512 MiB container for 300 seconds and 64 MiB output,
in addition to calibration. No SQL or CPU measurements, host admission
verdict or score. Background work and two extra system calls per
request can change the observed fractions. A switch within a call
does not identify the reason for every switch or measure its duration.

### Independent diagnostic after interruption

The corrected guest at `0896a70` stopped at host receipt 129 of 144
with competing work. Retain the rejected archive. Do not select
pairs or use any CPU data from it. Register one independent diagnostic
at that exact revision with fresh journals and boot, identical inputs,
workload, admission rules and thresholds. Move the redundant standalone
serial replay and standalone range recount to the offline stage.
The capture itself already runs both checks before the first pair.
Require every check and both guest replays before interpreting data.
Keep this last attempt even if it is interrupted.

### Cold switch results

The two orders at `e33df53` produced 640 retained scans and
944,640 requests. All diagnostic ranges matched the cold reference.
Each cell below shows the forward and reverse order percentages.
Each denominator is 47,232 requests per order.

| Request share | Normal 24 | Normal 128 | Deferred 24 | Deferred 128 |
|---|---:|---:|---:|---:|
| Stock wait decision | 33.40 / 34.23 | 97.70 / 97.67 | — | — |
| Diagnostic wait, no sampling | 63.66 / 44.48 | 98.01 / 97.17 | 98.50 / 97.82 | 98.01 / 97.68 |
| Switch inside read wait, scans 1–8 | 26.48 / 20.80 | 97.39 / 98.09 | 96.59 / 95.65 | 97.36 / 95.81 |
| Switch inside read wait, scans 9–32 | 29.78 / 21.95 | 97.15 / 97.28 | 97.74 / 95.14 | 96.45 / 97.22 |
| Switch inside read wait, full | 28.95 / 21.67 | 97.21 / 97.48 | 97.45 / 95.26 | 96.68 / 96.86 |

The normal path submitted 99.86% of requests with earlier buffers
remaining at 24 KiB versus 0.07% at 128 KiB. Deferral removed that
head start. The difference persisted after scan eight. The diagnostic
wait share at normal 24 with switch sampling was 30.66 / 23.11%.
The direction survives changes to the instrumentation, but the
magnitudes vary substantially. Never use these counts as a correction
for stock costs. ARM64 replay matched the desktop result digest
`a99254e617f060e00d92a8d3972ebd2d4320108bf5c034139d4aa1272b70a8c4`
over the canonical JSON without its trailing newline.

Build the waits packet at this revision and calibrate in a fresh root
as above. Use `p` for stock, `n` and `h` for normal and deferred, and
`v` and `d` for the corresponding switch-sampled versions.

```sh
python3 -m lab.switch_probe runs/switch runs/calibration --run runs/demand-build/waits.tar > runs/switch.json
python3 -m lab.switch_probe runs/switch runs/calibration > runs/replay.json
cmp runs/switch.json runs/replay.json
```

## Pin budget hypothesis

The 16 MiB cold scans reported prefetch capacity 11 at 128 KiB.
The [buffer manager](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/buffer/bufmgr.c)
estimates additional pins by subtracting eight private slots and any
overflow from its per-backend allowance. If 11 reflects that allowance,
three pages remain. The read stream may wait for earlier buffers to
be released when it cannot issue a full pending request, then issue a
shorter one. This could explain why the same three-page ranges have
different submission positions.

Before capture, predict a shift already at 32 KiB. At 16 MiB expect
the same ranges as 24 KiB with under 10% early submissions at 32 and
128 KiB. At 24 MiB predict that 32 KiB will reach four pages and
exceed 90% early submission, while 128 KiB still has under 10% early
submission. Expect over 90% early submission at 24 KiB throughout.
Compare stock and unsampled normal diagnostics in both orders, with
eight cold scans per setting after warmup. Require equal stock and
diagnostic request counts and capacity per scan, exact contiguous
coverage and the same answers. Compare request shapes, not costs.
Use the separate switch-probe budgets and controls. This changes
shared buffers, so multiple mechanisms could change together.

### Pin budget result

At `ed3aa8a` all 192 scans qualified. Across both orders each row
had one request count, maximum request size and early share. Stock
waits are the forward and reverse percentages. All 16 MiB diagnostic
sequences in this probe matched the original 24 KiB sequence. At 24 MiB the
sequence changed as larger requests became possible.

| Shared MiB | Limit KiB | Requests | Largest pages | Early | Stock waits |
|---:|---:|---:|---:|---:|---:|
| 16 | 24 | 1,476 | 3 | 99.86% | 41.47 / 32.51 |
| 16 | 32 | 1,476 | 3 | 0.07% | 97.98 / 97.51 |
| 16 | 128 | 1,476 | 3 | 0.07% | 97.93 / 98.36 |
| 24 | 24 | 1,476 | 3 | 99.86% | 48.98 / 59.00 |
| 24 | 32 | 1,108 | 4 | 99.73% | 16.72 / 17.17 |
| 24 | 128 | 494 | 9 | 0.20% | 99.27 / 99.09 |

The prediction held. At 128 KiB prefetch capacity rose from 11 to
17, consistent with the increase from three to nine pages per read.
A high wait fraction with 494 requests says little about total CPU.
ARM64 replay matched canonical JSON
`64c613e38d58f6db0fbaa1cbba3c3665f32b047a828523240ebf128c9e73cd4a`.
Repeat the switch commands with `--pins` on capture and replay in a
new root using the same build and calibration procedure.

### Connection limit control before capture

Hold shared buffers at 16 MiB, keep one scan client, and vary
`max_connections` between 80, 100 and 120. Test 16, 24, 32 and
128 KiB in both orders with the same controls and eight cold scans
per setting. Predict maximum actual read sizes at 128 KiB of at
least four pages, three and two respectively. Predict over 90%
early submission at or below these sizes and under 10% above.
Expect the change at 32 KiB between 80 and 100 and at 24 KiB
between 100 and 120. Admit all 384 scans or none. Preserve failed
predictions. No changes to any installed server.

### Connection limit result

An initial launch supplied an invalid buffer setting and failed before
the first scan. Keep the empty capture. A shell expansion test now
checks the generated schedules. At `1da298a` the corrected probe retained
384 scans. The connection ceiling changed without adding clients.
Each range below spans the two orders. Early shares come from the
diagnostic server and wait decisions from stock PostgreSQL.

| Connection ceiling | Largest read at 128 KiB | Early at 24 KiB | Early at 32 KiB | Waits at 24 KiB | Waits at 32 KiB |
|---:|---:|---:|---:|---:|---:|
| 80 | 5 pages | 99.86% | 99.73% | 37.23–37.62% | 11.19–14.69% |
| 100 | 3 pages | 99.86% | 0.07% | 30.18–35.05% | 96.70–97.26% |
| 120 | 2 pages | 0.04% | 0.05% | 96.61–97.72% | 95.74–97.02% |

All predicted submission thresholds held in both orders. At 128 KiB
the reported capacities were 13, 11 and 10 pages, respectively.
The largest observed read was always eight pages smaller. At 16 KiB
99.91% of requests were early across settings, yet stock wait shares
ranged from 78.64% to 92.25%. Submitting early does not guarantee
completion before use. The amount of intervening work matters.

Reproduce with `--connections` instead of `--pins` in another new
root. No measurements here authorize a change to connection limits,
buffer sizing or read policy. The fixture has few buffers per
potential backend. Check a larger budget before generalizing.
ARM64 replay matched canonical JSON
`50af52d94f7f52f9fe4bc40e274bfc5a8da9b20da3819769390bd6dbdf3b81a8`.

## Fixed-width intervention result

The independent guest at `0896a70` passed both registered profile
tests. The four cells covered 24 pairs, 1,536 retained scans,
2,132,232 requests and 240 scheduler snapshots. All 144 host receipts
were clear across 1,062 samples. The maximum gap was 261 ms.
No new workers or CPU throttles were observed. The ordered reference
recount matched the [prior serial control](observer-reads.md#control-result).
Both delay controls qualified. No per-request switch sampling or
artificial delays were active during these pairs.

Here A is the normal path. In the first row B is normal 128 KiB and
A is normal 24 KiB. In the remaining rows B withholds look-ahead
until earlier buffers have been consumed at the same limit as A.
Each row summarizes eight pairs. Shares are medians for each member.
CPU columns are medians of within-pair changes in backend plus I/O
worker scheduled CPU. No SQL durations were recorded.

| Comparison | Wait A → B | Signal A → B | CPU 1–8 | CPU 9–32 | CPU 1–32 |
|---|---:|---:|---:|---:|---:|
| Normal 24 → 128 | 15.72 → 99.00% | 15.52 → 98.94% | +29.17% | +34.54% | +33.75% |
| Defer at 24 | 14.86 → 97.35% | 14.68 → 97.30% | +27.50% | +32.73% | +29.79% |
| Defer at 128 | 98.95 → 98.60% | 98.90 → 98.53% | −0.44% | −0.34% | −1.02% |

| Profile | Early at 24, normal → deferred | CPU at 24 | Joint passes | CPU at 128 | Specificity |
|---|---:|---:|---:|---:|---|
| Stream | 99.84 → 0% | +31.27% | 4/4 | +0.02% | Pass |
| Cold | 99.86 → 0% | +25.29% | 3/4 | −1.50% | Pass |

When the reader lost its head start at 24 KiB the median worker
call count changed by +0.01%, worker CPU by +68.59% and backend
CPU by +15.56%. Backend voluntary switches increased by 490.12%.
All eight pairs exceeded +5% CPU in scans 9–32. The early scans
alone cannot explain the difference. The intervention reproduces
much of the direction and scale of the CPU gap with the same
ordered requests. This supports a contribution from coordinating
the backend and workers. A sleeping backend does not spend CPU
while asleep. Deferral also changes the stream's control flow.
We cannot assign a fraction of stock CPU to waiting or infer SQL
latency, storage device behavior or a general limit recommendation.
The supervised stock wait study remains inconclusive.

### The exception

Keep cold pair two at 24 KiB. The wait share rose by 59.63 points
and the signaled share by 59.78 points, but CPU rose only 1.26%.
Across scans 1–8 it fell 34.09%, then rose 13.94% across 9–32.
Post-hoc inspection found 5,676 and 5,722 involuntary backend
switches in the first two deferred groups versus two and four on
the normal path. Three of the 32 eight-scan comparisons at fixed
24 KiB had negative CPU changes. Each had at least 2,994 involuntary
backend switches on the deferred path. The counters do not identify
the cause. This is a lead for a new study, never an exclusion rule.

Recreate the group breakdown only after the independent recount.
The CSV retains both execution order and comparison direction.

```sh
python3 -m bench.observer.wait_windows runs/review.json runs/check.json > runs/windows.csv
```

The two guest replays matched the provisional result. The ARM64
verifier reproduced the six reports and the host transcript, and
rejected changed settings, verdict, process counters, I/O counts and
a truncated host log. SHA-256 values below include the final LF.

| Report | SHA-256 |
|---|---|
| Diagnostic | `edf7ed84f3c4827a6b2f7c5eda447d0c8e48d7ca1e1aaa6c7b9f649063d0efd5` |
| Reference | `cdeec172555ee8345acbe9573322f0b3842b3ebc770ad30cabc7d9c8c23e79af` |
| Independent | `87689e2706148dbad796ff8451024badbead4549f91591b0686321aea75e6914` |
| Preflight | `5b858d109d2651ac770ec08c92e9d54c88f2337c03435b5010ffd9f66972c4e7` |
| Calibration | `fd4c053487beef871fa57eab5acccef78ce8597295661fa5cfbedd312b6a2ff3` |
| Overlap | `3e541a03adacca375fc602b293d9c09efb872ddcc3ae0dd0cbcedf545800ae3a` |
| Groups CSV | `5f66601a47c1f85832e63aa1d4f200342ae8327769c2c607d731d02cf90bd1f3` |
