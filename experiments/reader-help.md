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
