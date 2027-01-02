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
