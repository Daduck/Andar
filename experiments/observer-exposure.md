# 7b.2 · Sustained and cold scan protocol

Registered before measurement. [0016](../docs/decisions/0016-range-observer.md)
holds. The last [stock study](observer-quiet-results.md) spent 56 of 64
scans entirely inside shared buffers. Test whether a larger working set
keeps the path exposed and whether controlled eviction makes repeated
scans reproducible. Neither change implies physical device reads.

## Work and budget

Use the original controller, local image and the exact stock PostgreSQL
19.0 executable in the reviewed [binary packet](observer-binary.md).
Bind both executable hashes, packet, image and revision before launch.
Use one fresh, isolated cluster per stage and cell. No network, swap,
mounts, parallel build or other timing work. Two CPUs, 512 MiB, 15 minutes
and 128 MiB of retained output per cell per stage. Process sync at 8 and
128 KiB, then worker at 8 and 128 KiB. Preserve rejected attempts. Never
retry a valid noisy pair or select a passing subset.

Increase the frozen fixture to 400,000 rows with the same keys and
values. Require 1,770 heap blocks, 8192 bytes each, aggregate
560,001,400,000 and point answer 294. Keep 2 MiB of shared buffers,
one backend, effective I/O concurrency 16, no autovacuum or parallel
query. For each profile restart the server before each member, prepare
the aggregate, exclude one warmup and sum 32 executor times in integer
microseconds. Use EXPLAIN ANALYZE with BUFFERS, TIMING OFF and JSON.
Exclude setup and cache manipulation. Keep all plans and final answers.

1. **Stream** runs the scans consecutively. Require at least 75% of the
   heap as shared reads on every measured scan. Even 256 resident blocks
   cannot cover a quarter of the heap.
2. **Cold** uses the disposable cluster's pg_buffercache extension to
   evict only the synthetic table before each measured execution. Require
   all 1,770 blocks read and zero hits each time. Do not reset host caches.

For both profiles require reads plus hits equal to heap size on each
pass, correct plan and work, no missing observations and positive stock
times. In each cell run three adjacent stock/stock pairs per profile
in the order above. Use the absolute difference divided by the first
member. Require equal read and hit totals and at most 5% variation in
**all 24 pairs**. Report exposure and time failures separately.

## Correctness and cost

Independently verify binary capture on the enlarged fixture in all four
cells. Check planning, cold and warm coverage with 64 MiB buffers, point
and scan answers, prefetch, single reads, retries, errors, cancellation
and recovery. Keep the 7b.1 count and ticket checks. Run one untimed
member per profile and cell with the 2 MiB settings and summary timing
disabled. The larger buffer pool for the warm correctness check keeps
the 1,770-page heap below a quarter of that pool. At the original 32 MiB
the heap could trigger bulk scan behavior even for the warm control.
This pre-run adjustment leaves both 2 MiB measurement profiles unchanged.
Check every execution against completed heap blocks, reject
duplicates within a pass and replay completed pages in append order.
Require two byte-identical offline evaluations and an independent count.
A correctly captured low-exposure pass still fails exposure.

Only if both stages pass, use the [original paired protocol](observer-study.md#observer-cost)
for each profile and cell with a new stock pair and five alternating
stock/binary pairs, retaining these workloads. Require complete traces,
equal work, unchanged answers, stock variation at most 5%, median loss
at most 5% and inclusive lower quartile at least −10% in every cell.
Keep 7c closed on any failure. A pass still requires a recorded adapter
decision. A separate Linux guest SQL check and ARM64 replay are
independent controls. Do not pool timings across hosts.
