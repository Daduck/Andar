# 7b.2 · First eight scans and worker creation

## Before capture

In the [rejected scheduler study](observer-scheduling.md#descriptive-findings),
scans 1–8 contributed 55.8%, 82.0% and 76.1% of the signed SQL gap
in the three pairs above 5%. In the [earlier guarded control](observer-activity.md#result)
only one of five such pairs reached half. Keep the two histories separate.
This is a new diagnostic. It cannot qualify observer cost or forwarding.

**Primary question.** In a fresh set of identical stock runs, does
the first group of eight scans contribute at least half the total
slowdown in a strict majority of pairs above 5%? For each failure,
orient all four differences as slower full run minus faster full run.
Use exact microseconds. The four signed differences must sum to the
32-scan gap. A negative contribution counts against the hypothesis.
Do not clip contributions above 100%. A tie or zero failures gives
no positive finding. Report all four groups and retain the original
5% whole-run rule. Never trim early scans or retry measured pairs.

**Secondary observations.** Report guest CPU and runnable queue time
for each group and the first boundary at which a new I/O worker appears.
Compare worker growth in failures and other pairs descriptively.
Database CPU, I/O worker CPU, elapsed time and SQL time overlap.
Do not infer causation or exact scan-level attribution.

## Fixed schedule

Use the [guarded schedule](observer-activity.md#fixed-schedule) and
the same stock binary, image, isolation and buffers on one x86-64 guest.
First qualify the million-row widths. Then run one untimed stock member
per method, limit and profile with all five snapshots. Require all
256 read counts to match the same-boot reference before timing.
Allow one fresh timed matrix of 24 pairs with the original 144 host
checks. Keep one excluded warmup, the 32 measured scans and the final
answer. Restart each server. Limit each cell in each stage to 900 seconds,
two CPUs, 512 MiB and 128 MiB of output. Keep all failed attempts.
Require two guest replays, an independent recount of raw SQL and
counter evidence and a separate ARM64 replay.

## Worker identity

Snapshot after warmup and after scans 8, 16, 24 and 32. Record both
ends of each snapshot using guest uptime. Verify the Linux clock tick
rate. Require the original backend and all previously observed workers
with unchanged parent, role and start tick, and monotonic counters.
Allow only additional I/O workers under the same postmaster within the
existing two-to-eight worker limits. Require a new start tick strictly
after the previous snapshot closed and no later than the next opening.
Reject ambiguous boundaries, replacement, disappearance or counter
regression. Preserve first-seen lifetime readings separately from
matched deltas. Never invent a baseline for a new worker. Workers
that come and go entirely between samples may be missed.

The [process start tick](https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html)
and [uptime](https://man7.org/linux/man-pages/man5/proc_uptime.5.html)
are compared only at 100 ticks per second. Each group records elapsed
centiseconds, container CPU microseconds and per-task CPU and runnable
queue nanoseconds. The [scheduler counters](https://docs.kernel.org/scheduler/sched-stats.html)
span the client gaps and, for cold scans, the fixture evictions. SQL
times cover execution only. Worker ordinals are local to a member.
The first sighting stores lifetime values and an offset from the
group start. Later groups use differences for that same identity.

## Reproduce

Use the [supervised channel](observer-activity.md#capture-and-replay)
and a clean guest. Reserve standard output for the host protocol during
timing. Keep all roots private and use fresh output directories.
Run the [scheduler preflight](observer-scheduling.md#capture-and-replay)
and [width study](observer-widths.md#reproduce) first.

```sh
python3 -m lab.exposure group-check runs/groups runs/capture --width-journal runs/million --run runs/binary-build/binary.tar > runs/groups.json
python3 -m lab.exposure group-stock runs/stock runs/capture --width-journal runs/million --group-journal runs/groups --run runs/binary-build/binary.tar
```

The second command recomputes both gates from the journals before
launching any timed container. Save the independent Windows transcript
as `runs/host.log`. Repeat the timed replay twice, match the provisional
report except for the terminal newline, and check the raw records.

```sh
python3 -m lab.activity runs/stock runs/host.log
python3 -m lab.exposure group-check runs/groups runs/capture --width-journal runs/million > runs/untimed.json
python3 -m lab.exposure group-stock runs/stock runs/capture --width-journal runs/million --group-journal runs/groups --host-log runs/host.log > runs/review.json
python3 bench/observer/check_stock.py runs/stock runs/review.json runs/width.json --group-journal runs/groups --group-report runs/untimed.json --details
```

The capture revision c18e9df includes the SQL recount. Use 87384c6
or later for the separate task history and first-eight recount.
The older scheduler format still requires strict rejection on growth.

## Separate coverage check

If neither the untimed nor timed matrix observes a worker start, the
pair study alone cannot validate live growth. In that case run one
separate untimed exercise on the same isolated stock build. Increase
concurrent read demand in a disposable fixture, leaving worker settings
unchanged. Use at most eight clients and four groups of eight reads
per client, 512 MiB, two CPUs and 90 seconds. Require an initial
worker set, at least one provably later start and a subsequent delta
for that same worker. Keep the exercise separate from the 24 pairs.

## Result

The hypothesis did not hold in this run. Scans 1–8 accounted for at
least half the signed SQL gap in **one of four** pairs above 5%.
The three synchronous failures had their largest contribution in
scans 25–32. Keep all 32 scans. Neither dropping early scans nor
fixing the number of I/O workers follows from this evidence.

The capture at c18e9df matched the width reference in all 256 untimed
scans and all 1,536 measured scans. Both guest replays matched. The
host recorded 144 boundaries, 870 samples and a maximum gap of 201 ms.
Twenty pairs stayed within 5%. Median absolute variation was 0.902%
and the maximum was 17.439%. Signed changes below use the first run
as denominator. Positive means the second run took longer.

| Method | Limit KiB | Profile | Pair 1 | Pair 2 | Pair 3 |
|---|---:|---|---:|---:|---:|
| sync | 8 | stream | +1.115 | -2.875 | -0.650 |
| sync | 8 | cold | +5.343 | +0.769 | -0.324 |
| sync | 128 | stream | +0.295 | -0.505 | +5.798 |
| sync | 128 | cold | +1.040 | -0.338 | +17.439 |
| worker | 8 | stream | -0.424 | -1.035 | -1.295 |
| worker | 8 | cold | +0.468 | -0.248 | +0.013 |
| worker | 128 | stream | +1.485 | +0.252 | -1.043 |
| worker | 128 | cold | +0.638 | -15.524 | +3.737 |

### Where the gap occurred

These are milliseconds, slower full run minus faster full run.
The first four columns of measurements sum to the SQL gap. CPU
and queue differences cover the backend across all four intervals.

| Pair above 5% | 1–8 | 9–16 | 17–24 | 25–32 | First share | CPU | Queue |
|---|---:|---:|---:|---:|---:|---:|---:|
| sync 8 cold 1 | 13.238 | 19.378 | 17.875 | 37.012 | 15.13% | +88.027 | -0.056 |
| sync 128 stream 3 | 23.208 | 20.455 | 6.739 | 32.298 | 28.06% | +82.857 | -0.106 |
| sync 128 cold 3 | 59.341 | 71.426 | 46.163 | 78.551 | 23.23% | +255.910 | -0.071 |
| worker 128 cold 2 | 466.541 | 116.853 | 5.211 | 9.036 | 78.06% | +355.243 | -92.082 |

In worker 128 cold pair 2, all eight initial scans were slower in
the slower full run, by 52.792 to 67.305 ms per scan. The first
group contributed 466.541 ms of the 597.641 ms gap.

All four slower members had higher backend CPU time and lower guest
run queue time. In the three synchronous failures the queue difference
was under 0.11 ms. No interval recorded container CPU throttling.
The guest cannot explain why the same work used
more CPU. Instrumentation may also change timing.

### Worker creation

The untimed worker 8 KiB stream member gained a worker during the first
group. Four further starts occurred in the timed worker 8 KiB cold
profile. The first member of pair 2 gained one worker in scans 9–16
and two in scans 25–32. The second member of pair 3 gained one in
scans 25–32. Both pairs stayed within 5%. The separate coverage
exercise was unnecessary. The sample is too small to conclude that
worker creation is cheap or harmless.

Worker 3 in the first member of pair 2 illustrates the accounting.
Its first reading was 13.9582 ms of lifetime CPU. The next two
intervals added 60.9873 ms in total. The three workers first seen
at the last snapshot have no later delta. The snapshots locate a
birth within a group of eight scans. They cannot associate it with
a specific read request.

### Independent verification

The ARM64 host recounted the earlier studies from archived SQL at
87384c6. At d11909b it reproduced all three reports from the new
guest archive byte for byte, checked the separate host transcript,
and independently reconstructed task histories and signed changes.
The following SHA-256 values refer to the reports including the
terminal newline. No raw timing comparison spans machines.

| Report | SHA-256 |
|---|---|
| Width | `898b2589a1a15f13762ba12bed2ff1116272e1b66818c07b34628c509a8f53a8` |
| Untimed groups | `7b73cebe2ce7ff0da5edbad22188a4df8bbcbbd67f7b4d6c05de3b58765370e4` |
| Timed groups | `967dbcf580925b998416c645a08e1d96b60e3a54f3e6ecec06f55edc47cdde1d` |
