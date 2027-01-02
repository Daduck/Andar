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
