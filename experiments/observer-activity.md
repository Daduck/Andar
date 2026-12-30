# 7b.2 · Admission around each stock member

The [previous guest study](observer-guest-results.md#limits) left an
eight-second ambiguity near the first measurement. Hypothesis before
new timing: a synchronous host check bracketing each SQL block, with
samples during the block, can detect competing jobs missed by an
independent poll. The timing hypothesis remains that every pair of
identical stock runs agrees within 5%.

## Fixed schedule

Use the [million-row guest protocol](observer-widths.md#independent-guest-control)
including a same-boot width qualification, independent recount, pinned
packet, separate server starts and two full offline replays. Use the same
four cells in order, two profiles, three pairs, one warmup, 32 scans per
member, two CPUs, 512 MiB, 900 seconds and 128 MiB of output per cell.
One dedicated idle x86-64 guest may supply the 24 pairs. Use the ARM64
host for verification. Keep the earlier diagnostic and all rejected
attempts. Do not retry unfavorable pairs or launch candidate timing.

## Host evidence

Keep the existing household admission and job supervisor. Before the
server start, immediately before submitting each SQL block, and after
the client returns, require an ordered reply from the physical host.
Use the existing process pipes and pinned SSH connection. No listening
port, container network, shared filesystem or clock alignment is needed.
Check desktop inactivity and the declared competing process list.
Use a monotonic clock to measure sample gaps and record CPU scheduling
pressure alongside the decision. Target 150 ms between samples while
a member is open. Reject a gap over 500 ms, a missing or late reply
(two seconds), an unknown reading or any observed competition.
Do not allow a later clear reading to erase an earlier rejection.
Keep the host log and partial output. Never promote partial reports.

Exercise the refusal paths with synthetic cases first. Require all
48 members, matching host and guest receipts, exact per-scan agreement,
exposure and the original 5% rule. Monitor overhead, unlisted jobs and
short bursts between samples remain limitations. The check cannot
prove that a machine was otherwise idle or explain timing variation.

## Capture and replay

The Windows side uses [watch.ps1](../bench/observer/watch.ps1) inside
the normal supervised job. Supply the verified desktop activity script,
the operator's idle threshold, a fresh private journal path and the
reviewed child executable and argument line. Keep SSH noninteractive,
with a pinned host key and no forwarding. The guard needs both standard
streams, so do not disconnect standard input. Before a new transport
is used, run the wrapper with `-Probe` and the guest command
`python3 -m lab.activity --probe`. Use a separate log. This exchanges
144 reserved messages without launching PostgreSQL. Verify the exit
status and the `probe` diagnosis. A probe cannot qualify a study.
The host bounds its wait for the probe so a buffered pipe fails closed.
Run the existing
[width study](observer-widths.md#reproduce) first. On the guest the
supervised child runs the following capture command. Reserve standard
output for control messages and send diagnostics to a private log.

```sh
python3 -m lab.exposure guarded-stock runs/stock runs/capture --width-journal runs/million --run runs/binary-build/binary.tar
```

For each restart, `open` checks admission, `begin` brackets the start
of the query pipeline and `end` follows its return. A random run ID,
method, width, profile, pair index, member index and boundary identify
each exchange. The host writes the decision before acknowledging it.
Each response includes a sample count, largest gap and elapsed time
in milliseconds, and an aggregate CPU percentage for the interval.
The CPU reading includes the VM and is descriptive. It cannot attribute
load to a process. Known builds, runners, media tools, activity and
missing observations can veto the block. The Windows process list is
explicit in the script. It does not cover every possible application.

The container reads exactly the build packet before accepting replies.
It receives no host paths, privileges or credentials. A refusal stops
the matrix. Keep the failed job's private logs and any partial archive.
Never resume a rejected member or treat a missing receipt as success.
The capture writes a provisional `runs/stock/pending.json` only after
the full matrix finishes. Copy the independent Windows transcript to
`runs/host.log` and compare the two complete replays with the pending
report, allowing only the terminal newline to differ.

```sh
python3 -m lab.activity runs/stock runs/host.log
python3 -m lab.exposure guarded-stock runs/stock runs/capture --width-journal runs/million --host-log runs/host.log > runs/replay-a.json
python3 -m lab.exposure guarded-stock runs/stock runs/capture --width-journal runs/million --host-log runs/host.log > runs/replay-b.json
python3 bench/observer/check_stock.py runs/stock runs/replay-a.json runs/width.json --details
```

The independent SQL recount checks the original timing rule. It cannot
replace the host comparison. Require both checks. Never export the
private transcripts, raw plans or machine identity to the website.

For a stopped job without a complete stock archive, inspect the Windows
file alone with `python3 -m lab.activity --diagnose runs/host.log`.
The count covers acknowledged ends only. A complete log still reports
`awaiting verification` until checked separately against the archives.
Truncated records, reordered requests and continued work after a refusal
are errors. A rejected or empty transcript cannot qualify an experiment.

## Result

The [protocol](observer-activity.md#fixed-schedule) was registered at
b396df2 before capture at 114a1a4. The Windows host and guest agreed on
**144 of 144 boundaries** across 48 members. The 850 recorded samples
had a maximum gap of 214 ms. No configured competitor, user activity
or missing reading was reported during those intervals. The timing
gate **failed**. Keep [7c on hold](../docs/decisions/0016-range-observer.md).

Before timing, the guest repeated the width study. It qualified all
256 scans with 710,294 operations and 1,065,216 pages. All 1,536 stock
scans then matched that reference. The table shows absolute variation
relative to the first run in each pair. The median was 1.44%. The
decision used unrounded values, retaining all pairs.

| Method | Limit KiB | Profile | Pair 1 | Pair 2 | Pair 3 | Within 5% |
|---|---:|---|---:|---:|---:|---:|
| sync | 8 | stream | 1.845% | 3.223% | 2.534% | 3/3 |
| sync | 8 | cold | 14.162% | 2.705% | 0.816% | 2/3 |
| sync | 128 | stream | 1.869% | 0.001% | 0.158% | 3/3 |
| sync | 128 | cold | 1.351% | 1.322% | 0.612% | 3/3 |
| worker | 8 | stream | 0.346% | 8.134% | 0.863% | 2/3 |
| worker | 8 | cold | 0.629% | 36.148% | 12.603% | 1/3 |
| worker | 128 | stream | 0.184% | 0.003% | 1.194% | 3/3 |
| worker | 128 | cold | 2.839% | 1.532% | 17.050% | 2/3 |

The largest gap occurred in worker 8 cold pair 2. The second member
was faster on all 32 scans. SQL execution totals fell from 3,842,730
to 2,453,655 microseconds. The corresponding host intervals fell from
4,125 to 2,672 milliseconds. Those intervals include the warmup, client
and control traffic. They are a cross-check on direction only. In
worker 128 cold pair 3 the last eight scans alone differed by 84.23%.
Neither pattern identifies why the work took different amounts of time.

Two guest replays reproduced the complete report. A separate ARM64
host matched the width and stock reports byte for byte, verified the
Windows transcript and independently recomputed the SQL comparisons.
The controller also verified the transcript, replayed both journals
and regenerated the dashboard projection. No candidate was timed.

Two setup attempts ended before any timed member. The first produced
no guest report. On the second the first admission timed out. A duplex
pipe test reproduced the transport problem. A different installed SSH
client completed all 144 test exchanges using the same pinned host key.
The successful run used a fresh boot, the same packet and the original
deadline. The reusable probe and stricter offline transcript checks
were added after the capture revision.

**Decision.** Keep the host checks. They close the previous ambiguity
at the measurement boundaries but cannot distinguish CPU execution,
waiting for a virtual CPU and database waits. Before another timed
study, check whether guest scheduling counters are available for the
database backend and I/O workers without changing the workload.
