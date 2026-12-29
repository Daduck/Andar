# 7b diagnostic · Read visibility on stock PostgreSQL 19

The two [7a controls](io-study.md) each showed three shared reads but
four resident main-fork blocks after a cold point lookup. A warm scan
hit 222 blocks and added no reads. Before proposing instrumentation,
test what PostgreSQL's own counters distinguish.

## Registered comparison

Use a fresh disposable Linux container per method (sync, worker), the
same pinned image, SQL fixture, resource limits and isolation as 7a.
Restart before each cell. Test 8 KiB and 128 KiB io_combine_limit with
fixed 32 MiB shared buffers, effective_io_concurrency 16, no parallel
query and no autovacuum. Test an indexed lookup and a full scan.
Check point and aggregate answers in the setup. Use three consecutive
EXPLAIN ANALYZE calls in one backend after restart. Cold means a new
server buffer pool. The kernel cache is uncontrolled.

Hypothesis: read operations can combine multiple blocks on the first
scan with the higher limit. Read calls alone then undercount pages.
Compare per-backend relation reads, bytes and hits across a no-query
interval and each of the three plans. Flush backend statistics between
samples. Record the plan root's shared read and hit blocks separately.
Include possible catalog and observer work in the backend delta.
Treat a nonzero no-query read delta, a partial block or a mismatch with
plan reads as unresolved attribution. Never subtract estimated overhead
or infer block IDs from counts. Record both warm passes and both I/O
methods. No timing comparison, driver change or automatic promotion.

Verify exact plan types, row counts, block size, settings, monotone
counters and positive scan coverage. Keep the original data and twice
rebuild the projection. Stop after two containers with five minutes
each and 4 MiB evidence each. This cannot establish submission order,
completion, overhead of an instrumented build or full 7b coverage.
