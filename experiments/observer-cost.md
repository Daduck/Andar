# 7b.2 · Mapped observer cost

## Before timing

The [split stock matrix](observer-placement.md) and untimed A2
correctness exercise are separate prerequisites. Require full offline
reproduction, independent counts and ARM64 verification before starting
the study. Bind the input reports and packet by hash. Use the same
dedicated guest, four vCPUs, 8 GiB, native x86-64 container and pinned
PostgreSQL 19.0 build. Require the exact stock executable in both
packets. No other workload on the physical host. Require a fresh A2
correctness and histogram pass on that boot. Every measured profile
must match the prechecked per-scan exposure.

Hypothesis: removing individual append syscalls brings the A2 observer
within the [original budget](observer-exposure.md#correctness-and-cost).
Keep the million-row fixture and 16 MiB of shared buffers. Test sync
8 and 128 KiB, then worker 8 and 128 KiB. One fresh isolated cluster
per cell, two CPUs, 512 MiB, 900 seconds, 128 MiB retained per cell.
Use split CPU masks, default worker scaling and I/O concurrency 16.
Each server restart runs a prepared aggregate, one excluded warmup,
32 measured scans and a final answer. Preserve the same eight-scan
censuses and full host checks. Require 288 clear receipts. No new
physical reservations, changes to other workloads or VM services.

For stream then cold, run one stock/stock pair and five stock/A2
pairs, alternating stock first on odd comparisons. Record every
execution plan with BUFFERS, TIMING OFF and SUMMARY ON. Sum the
32 executor times in microseconds. Exclude setup, markers, eviction,
snapshots and compression. Compress closed trace files losslessly
after server shutdown. Keep the 32 MiB raw limit per stream and
require exact ticket coverage, correct phase boundaries and complete
page coverage. Preserve page identities and replay each against its
frozen export.

Require absolute A/A drift at most 5% of the first member and
identical work, valid traces and answers. Calculate each change as
100 × (stock − A2) / stock. In all eight comparisons require median
at least −5% and inclusive lower quartile at least −10%. Retain
inconclusive and negative outcomes. One series, one independent
replacement only after external interruption, no individual retries.
Run two complete offline evaluations, a separate recount and an ARM64
replay. A pass still requires the adapter decision in
[0016](../docs/decisions/0016-range-observer.md).
