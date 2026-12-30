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
