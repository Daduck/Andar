# 7d.8b - Independent reader study

Follow the [phase plan](../docs/7d8b-plan.md). At `6509a03` the
controller replayed 300, 900 and 764 measured seconds, the original
and restricted seal controls, the 15/15 arrival decision and all
78 + 116 + 322 finite observations. Retain the screen at its original
revision and the separate failed second.

## Local reference registration

Hypothesis: serialized ownership and readiness can limit service
before the local byte loop does. Estimate separate costs. Use one
warm pass and five recorded passes per operation on each host. Sweep
8 KiB and 64 MiB buffers with 128 MiB of logical work per cell.
Measure a summing read, fill, contiguous copy, 8 KiB copies and
equal-buffer compare. Count one payload for each and report decimal
GB/s. Verify outputs and prevent elimination. Measure 100,000 atomic
increments per thread on one shared counter and on separated counters
at 1, 2 and 4 actors. Measure 100,000 round trips over an atomic word
between threads and between processes. Use native monotonic clocks.
Record calling thread cycles where supported. No affinity assumption.
Report medians and dispersion, no winner. This is a local reference,
not a physical memory traffic counter. Require matching controls on
all roles, under 512 MiB per workload, 60 s per child, 20 minutes per
job, under 256 MiB per journal. Keep setup outside timed regions.

## Finite registration

Keep the same 2,048 offers and Gray schedules. Add seeds 1201-1205
for development. For each 256-offer block rotate the group order by
three times the block index plus the seed, then use the same odd
multiplier and balanced widths. Reserve a separate permutation with
five times the block index for holdouts. Require distinct schedules.
Check the original grouped reader against a fixed assignment with
explicit claim accounting. Compare three alternative selectors using
that same accounting. Keep synchronization costs in all trials.

1. Choose the earliest ready head among all producers.
2. Visit local heads first and help a peer when none are ready.
3. Rotate over every head with a reader-specific starting offset.

Ownership stays with the first successful claimant until exact release
or generation retirement. Keep the two original logical streams per
two readers when depth is one. Preserve producer order within each
stream. Allow no transfer after claim. Include full rejections in
acknowledgements. Use a short complete ledger, including publication,
claim, completion and release timing. Retain the first saturation and
refusal neighborhood. Treat concurrent timestamp intervals as uncertain.

Screen at depth 16, two readers, 50 us gap. Warm all, run two equal
controls, then five paired seeds, alternating reference first on odd
seeds. Use no pause, one producer, all producers and one reader at
8 ms measured from ordinal 1024. Keep issue deadlines. Measure misses
first, then scheduled p99 and throughput on matched normal loads, with
5% A/A and paired bands. Test reduced timestamps. Select lossless
single-reader and single-producer policies by fewest simultaneous
release losses, then normal p99. Require fresh confirmation. Keep
the same job and journal budgets. All three native roles may execute
short synthetic controls. Primary timings belong to the Windows worker.

## First screen and follow-up registration

At `348763d` both native workers produced 91 reconciled observations
each. At primary depth all five Windows normal and one-writer trials
per policy passed. A single reader pause lost 1,862 pages with fixed
assignment and none under any helper. Across the simultaneous releases,
fixed, earliest, local and rotating lost 1,163, 969, 1,640 and 935.
Select rotating by the registered rule. ARM64 separately lost 1,835
with one reader parked and zero with help, but simultaneous totals were
311, 940, 245 and 1,272. ARM64 normal arrival lag already exceeded the
1 ms gate. No portable performance claim.

In rotating Windows controls median per-cell p99 queue time rose
from 3.3 to 100.1 us during simultaneous release. Worst cell scanned
64,611 slots instead of 17,408. Test the cost of unsuccessful ownership
operations by checking a slot before CAS. Separately test a whole-block
eight-accumulator comparison to reduce pressure on registers. Use
identical grouped rotation with private heads as the legacy reference
at depth 16, charging all arms for the same reporting and refusal checks.
Repeat the alternating five development inputs with normal and 8 ms
simultaneous release, two warm arms or more, and A/A. Retain a change
only for a clear reduction in losses and no normal regression. Keep the
original rotating helper for confirmation otherwise. No timing victory
from unmatched completions.

Map the reference and rotating helper at 1/4/16 producers, 1/2/4 readers
and 200/50/10/2 us intervals. At 16/2/50 inject one, four or sixteen
writers, one or both readers, and simultaneous reader/writer stalls,
for 1/2/4/8 ms. Use one paired development input per point (1201),
diagnostic only. Keep the original job budgets and exclusion rules.
Replay each Windows series on both other hosts. Exercise forced claim
competition, stale ownership, invalid references, death and retirement
in separate, untimed runs before interpreting results.

## Diagnostics and last development comparison

At `b947885` the primary five simultaneous releases lost 629 legacy,
687 fixed, 694 rotating, 1,835 prechecked and 1,530 with the blocked
comparison. Do not select either inner loop change. In rotating seed
1204, during the first 200 us after resumption, producers issued
1,342 pages and readers finished 406. In ordinary rotation at
`348763d` the median reader pair also lost 1,048 claim races to each
other per 2,048 offers. Test whether helping only a backlogged stream
cuts these redundant operations without worsening recovery. Check
local work first. Help only if a later head in the same stream has
also been published. Never wait for a future publication on a local
stream or transfer a claim. This tests a scheduling cost, not a way
to ensure both readers survive a process crash.

Use five alternating development inputs, normal and the same three
8 ms faults, legacy, rotate and backlog, warm each then legacy A/A.
Switch from rotating only if backlog has zero normal, one-reader and
one-producer losses, fewer races on every normal pair, fewer simultaneous
losses in aggregate and no >5% normal median p99 or throughput harm.
Keep this last screen distinct from fresh qualification. No additional
selection using holdouts. Same budgets as above.

## Holdout registration

The `25c77f4` primary screen reduced normal median claim races from
884 to zero but backlog lost 1,296 pages against rotating's 1,139
and legacy's 1,026 on simultaneous release. Reader-pause p99 rose
from 336.6 to 958 us (medians of five). Retain rotating for the
registered confirmation. An inspection timed out before launch.
No child started. A new fully admitted job supplied all 65 cases.

Freeze the private-head grouped legacy path against rotating with the
original comparison, slot search and shared reporting. No production
change. Primary host only. At 16/2/50 warm each path per condition,
then run five alternating A/A pairs on 1201, and five alternating
pairs per independent seed 1301-1305, reference first on odd seed
plus repeat. Use normal, one producer, one reader and simultaneous
producers. Keep 8 ms stalls. Reverse within each block. Total 248
observations. Same budgets. Require every normal member of both
paths to meet the normal gate. Require the candidate to pass every
single-actor interruption with no loss or saturation. Reject corruption,
incomplete evidence and unexplained loss. For scheduled p99 and
pages/s, reduce five repetitions by median per seed and arm. Require
absolute normal A/A median drift <=5% and the lower inclusive quartile
of paired signed gains >= -5%. No timing win unless Q1 exceeds +5%.
For simultaneous release use fewer lost pages, not survivor speed.
Compare mean losses per repetition within each seed. Require lower
total and Q1 of paired absolute improvements above both zero and the
larger absolute A/A quartile in pages. Record saturation and refusal
context independently. Unresolved saturation blocks continuous use
even on a statistical gain. Report both roles' cost separately. Retain
the [remaining gates](../docs/7d8b-plan.md#6-qualification). No extension
for noise and no second look at the holdouts.

## Native references

At `8f70b64` every role ran the [reference protocol](#local-reference-registration).
Read each row only as local context. Rates below are median logical GB/s
for 8 KiB / 64 MiB buffers. A comparison reads two equal buffers. A copy
also writes its destination. Neither counts actual bus traffic. The queue
instead constructs expected words while verifying a single atomic page.

| Role | Sum | Fill | Contiguous copy | Page copy | Verify | Streaming verify Q1–Q3 |
|---|---|---|---|---|---|---|
| Controller | 95.36 / 39.54 | 117.23 / 43.30 | 212.00 / 22.85 | 221.26 / 24.78 | 120.12 / 29.87 | 29.65–33.42 |
| Primary | 81.21 / 21.14 | 77.36 / 14.68 | 84.62 / 14.91 | 84.49 / 11.73 | 38.08 / 11.14 | 11.09–11.33 |
| ARM64 | 169.04 / 56.13 | 96.35 / 78.86 | 123.48 / 66.58 | 122.02 / 64.47 | 57.38 / 56.92 | 56.66–57.16 |

| Local role | Separate counters 1/2/4 (ns/op) | Shared 1/2/4 (ns/op) | Thread / process round trip (ns) | Calling thread cycles per round trip |
|---|---|---|---|---|
| Controller | 5.05 / 2.83 / 1.64 | 4.91 / 6.86 / 6.37 | 39.05 / 37.45 | 183 / 176 |
| Primary | 4.82 / 2.52 / 2.33 | 4.45 / 12.05 / 14.79 | 90.59 / 86.70 | 362 / 347 |
| ARM64 | 1.84 / 0.91 / 0.47 | 1.69 / 5.51 / 5.81 | 101.19 / 102.72 | Unavailable |

Atomic times divide elapsed time by aggregate increments. Only the
thread and process ping side and memory loops collect cycles on Windows.
Streaming sum, fill, copy, page copy and verification consumed respectively
0.119, 0.108, 0.205, 0.188 and 0.155 cycles/byte on the controller and
0.189, 0.272, 0.268, 0.341 and 0.359 on the primary. No clock-rate
conversion or ranking. Counter contention is measurable. Adjacent packed
tickets may also share cache lines. These controls do not isolate that
effect or establish a cause for any individual refusal.

## Ownership and interruption

Use the [original mapping](process-shadow.md) with no extra slots,
no new unsafe code and the same trusted supervisor, handles and
homogeneous ABI. Each finite descriptor has one publication in an
unreused private generation. A fresh epoch, the configured profile
and a start barrier bind the two roles. The legacy reference uses the
existing rotating private heads and grouped check, with common event
accounting and explicit refusal completion. The other paths compete
for the exact READY or FULL value. Only a successful acquire/release
CAS to the reader's claim tag permits progress. A losing reader skips
the range. Acquire the producer's release before accessing any words.
Check the descriptor identity, width and page tickets, then every
byte, before any accepted range is returned. Return each exact owner
ticket with release semantics. Roll back partial reservations before
publishing FULL. Acknowledge even a refusal. Only the owner completes
a claim with a release CAS to DONE. The next reader must observe DONE
with acquire ordering before advancing its private stream head.

Use one head per producer or per logical lane when there are more lanes.
This preserves the existing split of a single producer over two lanes.
There is no global completion order. Private, disjoint heads need no
claim CAS on the legacy path. The observation after reservation is a
sample. A ticket can be in transition between its ownership CAS and
counter update. A 512-slot scan can fail without 512 simultaneous owners.
No timestamp or counter grants permission to access a page.

The supervisor parks ordinal zero at five producer and four reader
boundaries. It kills the role or retires the generation before waking
it. Identical and stale attachments, a missing acknowledgement, mixed
profiles, last-word corruption, an out-of-range reference and late
completion cannot produce a seal. Four simultaneous claimants have one
winner for READY and FULL. Wrong, repeated and stale transitions fail.
Private failure mappings are discarded only after reaping both roles.
These tests passed on Windows and ARM64, including a forced collision
on the original wrapped queue. The original process fault suite also
ran on the primary. A helper may complete other streams, never a
claimed range. Claim tags overlap numeric states in later laps of
the original continuous protocol. They are confined to single-use
descriptors. No claim about safe continuous reuse follows from these
tests. A port would require separate lap and claimant identity.

## Scale and pauses

At `b947885` the rotating control completed all 17,408 pages and met
arrival bounds at 100,000 ranges/s with four producers and each of
1/2/4 readers. At 16 producers and two readers the highest tested
passing rate was 20,000 ranges/s. At 100,000 all pages matched but
p99 issue delay reached 1.246 ms. At 500,000 the same layout lost
3,596 pages. Four producers and four readers lost none at 500,000
but achieved 2.159 million pages/s against 4.25 million requested,
with p99 lag of 3.862 ms. That is late work. None of these short
observations establishes a sustainable maximum.

The table reports pages refused with fixed claims / rotating help.
Each cell covers a single development pair. The last columns refer
to the helper at 8 ms. Recovery measures time from planned resumption
until every range due before resumption has a completion or refusal.
A low recovery value can coexist with large losses.

| Paused writers / readers | 1 ms | 2 ms | 4 ms | 8 ms | Peak pages | Recovery µs |
|---|---|---|---|---|---:|---:|
| 1 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 99 | 134.4 |
| 4 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 0 / 0 | 81 | 227.0 |
| 16 / 0 | 0 / 0 | 0 / 0 | 0 / 9 | 260 / 362 | 512 | 372.1 |
| 0 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 337 / 0 | 92 | 82.6 |
| 0 / 2 | 0 / 0 | 0 / 0 | 192 / 150 | 831 / 871 | 512 | 197.6 |
| 4 / 1 | 0 / 0 | 0 / 0 | 0 / 0 | 23 / 0 | 80 | 136.5 |
| 16 / 2 | 0 / 0 | 0 / 0 | 60 / 0 | 604 / 494 | 512 | 661.3 |

With zero releases 512 pages cover about 3.01 ms at the average
170,000 pages/s. Seed 1201 schedules 166, 332, 680 and 1,360 pages
in the four intervals. At 4 and 8 ms the pool cannot accept all on
time if both readers are unavailable throughout. Pauses use absolute
deadlines. Actual arrivals can be late, readers can finish current
work and releases can overlap. Do not equate this calculation with
observed losses. When only producers pause, the demand arrives later
in a wave. There is no proof loss was physically inevitable.

## Confirmation result

At `c1ffb31` all 248 observations reconciled. A single functional
smoke pair on the controller had one timing failure before the primary
job. It was never a timing input. Two primary admission probes timed
out before launch. The same inventory checks ran from verified copies
of the probe scripts before the one qualifying job. No retries of
measurements. Each arm offered 435,200 pages per holdout condition.

| Condition | Legacy loss | Assisted loss | Assisted matches | Assisted peak | Trials with loss, assisted |
|---|---:|---:|---:|---:|---:|
| Normal | 0 | 0 | 435,200 | 140 | 0/25 |
| One producer | 0 | 0 | 435,200 | 107 | 0/25 |
| One reader | 8,569 | 0 | 435,200 | 105 | 0/25 |
| All producers | 6,158 | 7,745 | 427,455 | 512 | 24/25 |

Normal, single-producer and single-reader candidate gates passed.
All 25 paused-reader controls lost pages. Recorded reader pauses
lasted at least 7.754 ms. The two helpers matched 219,554 and
215,646 pages normally and 190,228 and 244,972 during reader stalls.
Each completed at least 41% in each such trial. This is observed
balance, with no scheduler fairness guarantee. With all producers
paused, 763 candidate requests were refused versus 612 in the control.

| Signed improvement | A/A Q1 / median / Q3 | Five paired seed values | Q1 / median / Q3 |
|---|---|---|---|
| Normal p99 % | 1.22 / 2.02 / 4.35 | -1.32, 5.53, 2.88, -0.15, -3.56 | -1.32 / -0.15 / 2.88 |
| Normal pages/s % | -0.058 / -0.043 / -0.024 | 0.023, 0.024, 0.064, 0.079, -0.024 | 0.023 / 0.024 / 0.064 |
| Simultaneous pages saved per trial | -100 / -39 / 132 | 71.6, 47.6, -305, -12.8, -118.8 | -118.8 / -12.8 / 47.6 |

Absolute total loss increased by 1,587 pages. The interval spans zero
and fails the 132-page control band. The direction is inconclusive,
and the capacity failure is decisive. Neither normal guardrail
demonstrates a win. One normal p99 A/A swing reached 17.91%.
No endurance port, fresh 15-cell campaign or 5/15/60 minute run.
Keep the [original failure](transaction-seal.md#endurance-result)
and [7d.5 block](../docs/decisions/0025-reader-assistance.md).

### Cost and backlog

Median within-trial quantiles in µs for the 25 normal helper observations
include waiting between scheduled arrival and acknowledgement.

| Interval | p50 | p95 | p99 | p99.9 |
|---|---:|---:|---:|---:|
| Issue lag | 19.3 | 268.0 | 311.8 | 334.8 |
| Reservation | 0.2 | 1.9 | 2.5 | 3.1 |
| Publication to claim | 0.2 | 1.0 | 3.8 | 27.1 |
| Verification | 3.7 | 7.0 | 16.9 | 32.3 |
| Release | 0.1 | 0.2 | 0.3 | 0.5 |
| Scheduled completion | 41.6 | 285.4 | 330.4 | 368.9 |

The normal median was 169,821 pages/s versus 169,769 in the control.
One 2,048-range trial moved 142,606,336 payload bytes. Demand of
1.393 GB/s is 12.5% of the primary streaming compare reference and
3.7% of the hot reference. Verification intervals sum to a median
8.081 ms per 102.4 ms schedule, about 0.079 core equivalents,
including interruptions. This corresponds to 17.65 logical GB/s
during these checks, about 46% of the hot 8 KiB reference. Mapping
and verification have different locality and instructions. The
corresponding release intervals total 0.257 ms. Producers fill scratch,
read it back and store shared payload. The reader loads it once.
This implies at least four logical byte touches, not a DRAM measurement.

Windows producer and reader thread CPU medians were 343.75 and
218.75 ms versus 375 and 218.75 ms. The counters include setup,
spinning and the start barrier, with coarse timer resolution. They
are not utilization fractions within the scheduled interval. Measured
cycles per matched byte were 9.44 and 6.38 versus 9.34 and 6.38.
The helper visited a median 23,104,139 heads and lost 873 CAS races.
Normal arrival lag dominated the tail. The screen's reduced timestamp
control also removed scan counting. Median paired p99 overhead was
0.89%, with individual swings in both directions. No claim of zero
overhead. Peak process-private commit plus one mapping was 10,335,232
bytes on the primary confirmation. No ARM64 memory or cycle samples
were inferred.

For the simultaneous holdouts, 160 ranges covering 1,360 pages
were due in the planned pause. The medians below use independent
event timestamps relative to planned restart. Count a refusal only
at the publication sample after partial rollback. The original
dashboard briefly counted eventual failures at issue time. Offline
reconstruction corrected 75 to 62 and 252 to 243. The decision uses
full trials and is unchanged.

| Elapsed µs | Issued | Published | Released | Refused |
|---:|---:|---:|---:|---:|
| 100 | 624 | 484 | 155 | 0 |
| 200 | 1,223 | 866 | 438 | 62 |
| 300 | 1,376 | 994 | 858 | 184 |
| 400 | 1,420 | 1,003 | 1,003 | 243 |
| 500 | 1,437 | 1,022 | 1,022 | 410 |

Medians need not add. Ranges may still be copying or checking.
At 200 µs median release demand to accept all issues by then from
empty would be at least 711 pages, about 29.1 GB/s of payload.
The observed 438 correspond to 17.94 GB/s across both readers.
A request can still be mid-reservation, so the gap cannot be
interpreted as a count of lost pages. Recovery including losses
took a median 361 µs versus 357.2 µs. Treat the two workloads as
unequal. The ledger brackets publication before the release store,
claim after the successful CAS and completion after ticket return
but before DONE. Preserve the full journal and up to eight neighbors
either side of the first observed high occupancy and first failed
issue. Overlapping intervals reveal no total order. No scheduler
trace establishes whether a gap was preemption, spin or cache cost.

## Reproduction and audit

Use a clean detached tree and a fresh private destination for each
capture. Run under the [host admission and serialization rules](../AGENTS.md).
The approved primary captures and two-architecture controls used locked
release examples, process isolation and managed household admission.
The controller replayed both sets. ARM64 independently reproduced all
579 primary observations and the holdout verdict. The 331 ARM64 trials
are separate diagnostics. No raw timing comparison across workers.
Transfers checked the pinned source, full SHA-256 and successful exit.
The following prefixes identify private compressed journals, in order
of capture. They are identifiers only. Verify full hashes before replay.

| Revision | Series | Primary observations / prefix | ARM64 observations / prefix |
|---|---|---|---|
| `348763d` | Screen | 91 / `4c8a78f42be19749` | 91 / `67022f408310035a` |
| `b947885` | Diagnostics | 185 / `b7e552d09a265428` | 185 / `afbdcfa2c222655c` |
| `25c77f4` | Contention | 65 / `d0ffeabab0ebd2d0` | 65 / `351ab59b95e77723` |
| `c1ffb31` | Confirmation | 248 / `fc654afdd247aa54` | Replay only |

For exact historical capture use each listed revision, including
`8f70b64` for the native references. The current reviewer also replays
all series. The following commands show a new synthetic run with the
current example. Run only the authorized series per role, one at a time.
Do not place a private worker on CI. Do not mix capture with other tests.

```sh
cargo build --locked --release --example page_queue
cargo test --locked --release --example page_queue
python -m lab.handoff
python -m lab.assist_fault
python -m lab.local_reference runs/reference.gz --capture
python -m lab.assist runs/screen.gz --capture
python -m lab.assist runs/diagnostics.gz --diagnostics --capture
python -m lab.assist runs/contention.gz --contention --capture
python -m lab.assist runs/confirmation.gz --confirm --capture
```

For offline review omit all capture flags. A zero exit on a completed
replay validates the ledger. Read the actual gates before deciding.
The timeline command at `1af8e8b` adds an offline calculation only.
ARM64 reproduced the corrected timeline and unchanged decision.

```sh
python -m lab.local_reference runs/reference.gz
python -m lab.assist runs/screen.gz
python -m lab.assist runs/diagnostics.gz --diagnostics
python -m lab.assist runs/contention.gz --contention
python -m lab.assist runs/confirmation.gz --confirm
python -m lab.assist_result runs/confirmation.gz
python -m lab.assist_result runs/confirmation.gz --timeline
```

Quarantine missing, incomplete or malformed files. Keep originals
and record exclusions separately. Do not retry failed measurements.
The review reports no hardware counter for disk or physical RAM.
No database was attached.
