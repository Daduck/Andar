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
