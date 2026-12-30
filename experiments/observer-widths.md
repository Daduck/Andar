# 7b.2 follow-up · Request widths before timing

Registered before new measurements. The [first run](observer-exposure-results.md)
exposed shared reads but did not exercise combined requests during the
measured passes. Hypothesis: increasing shared buffers while keeping the
heap fixed can expose combined reads on every pass without losing the
stream of shared misses. A configured limit is only an upper bound.

## Fixed work and budget

Reuse the [7b.2 packet, fixture, SQL, order and isolation](observer-exposure.md).
Use the reviewed PostgreSQL 19.0 binaries and a new disposable cluster
per method and limit, in order sync 8, sync 128, worker 8, worker 128 KiB.
Keep the 400,000 rows, 1,770 heap pages, one backend, concurrency 16,
no parallel queries, 64 MiB warm and fault controls, two CPUs, 512 MiB
container, 900 seconds and 128 MiB of retained output per cell.
No network, host mounts, host cache changes or candidate timing.

Restart for each profile at 2, 4, 8 and 16 MiB in that order. Run stream
then cold at each size. Keep one excluded warmup, 32 untimed executions
and the final answer. Evict only the fixture before each cold execution.
Use 2 MiB as the historical reference and 8 KiB as the single-page
control. Preserve every cell, including low exposure and rejected runs.

## Decision

Require the original plan, answer, record, fault and replay checks.
Count completed requests by length for each of the 32 passes separately.
Exclude planning, warmup, answer and fault work from width statistics.
For each pass require the weighted histogram to equal shared reads.
At 8 KiB require exclusively single-page requests. At 128 KiB require
at least half the shared pages in operations of two or more pages on
**every** pass. Require at least 1,328 shared reads per stream pass and
all 1,770 per cold pass. Report failed passes separately by criterion.

Only a buffer size meeting all conditions for both methods, limits and
profiles is eligible for a separately registered stock study. Prefer the
smallest qualifying size. Compare two complete offline reports byte for
byte. Check counts independently from raw records and replay on ARM64
when capacity permits. Never pool timings. Keep the 24-pair stock gate
and [7c hold](../docs/decisions/0016-range-observer.md) unchanged.
