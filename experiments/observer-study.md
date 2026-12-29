# 7b · Range observer registration

Use the [prepared control](visibility-prepared.md) as the independent
numerical reference. The question is whether each fixture block read
can be tied to a range and a terminal outcome, including a different
completion process. Do not equate an operation with one page.

## Build and isolation

Pin the official PostgreSQL 19.0 source archive (SHA-256
`a89fd70efbad6a08c7dbed8d4872e3af30170d9e5ca9dc7906523be95b4e692d`).
Use one unmodified build, then recompile the affected units with an
observer. Keep the same flags, compiler, prefix, libraries and
pg_prewarm and pg_buffercache from this release. Use the existing
pinned Linux image only as a runtime. Verify executable digests.
Each method (sync, worker) and combine limit (8, 128 KiB) gets a new
isolated container, local sockets only, two CPUs, 512 MiB, no swap,
one foreground job, 15 minutes and 128 MiB output. No host mounts or
resident databases. A smoke run may check plumbing before qualification.
Keep failed attempts and version corrections separately.

## Correctness

Start with the exact [7a fixture](frozen-results.md), clean stop, verify
and pin an export. Keep the same generation through restarts. Compare
all exported bytes after the study. Reopen through Rust. Observe only
this database, tablespace, heap and primary index. Keep run, restart,
owner, operation ID and handle generation distinct. Record relation
locator, fork, starting block, requested length, completion result,
status and order. Explicitly count any stage with no outcome and any
completion with no stage. Reject duplicate, unmatched or out-of-bounds
events. No replacement data may be served to PostgreSQL.

* At 32 MiB shared buffers run separate cold and warm prepared lookups
  and scans after restart, parallel query and autovacuum off, effective
  I/O concurrency 16. Compare completed blocks to each EXPLAIN root.
  Cover 3 point and 222 scan reads, exact scan range, 3 and 222 warm
  hits invisible below shared buffers. Count ranges by width. Verify
  SQL answers. Use pg_prewarm read mode on the first 16 heap blocks
  to exercise synchronous storage manager reads independently. Count
  advisory prefetch separately from demand reads. Never count advisory
  hints as returned pages.
* Test a one-block prefix on the first eligible multi-block heap read,
  a rejected read and a cancellation with a delayed read in the
  disposable observer build. These are injected outcomes, not real
  device failures. Only the wide cells need a partial-read trial.
  Require the successful retry to cover the missing tail, the error and
  timeout to reach the client, every outstanding read to terminate or
  remain explicitly unresolved, and a correct subsequent scan. Check
  the clean generation again after shutdown.
* Reconstruct the successfully completed blocks offline and compare
  original bytes with v1. Reject missing or reordered pairs, source
  changes and wrong generations. Use two offline reconciliations.
  No claim outside the two fixed relations, methods and settings.

## Observer cost

Hypothesis: per-request logging is too expensive at single-page width.
Measure elapsed execution time inside EXPLAIN, with per-node timing off.
Use eight consecutive prepared aggregate scans per member at 2 MiB
shared buffers so the 222-page scan exceeds a quarter of the pool.
Warm with one identical scan. Sum the eight reported execution times.
Keep read and hit counts. Do not time startup, export or plan construction.
Closed loop, one backend, same SQL, same cluster, restart before each
member. Compare to the unmodified build. First measure two unmodified
members (A/A), then five pairs per cell, alternating stock first on
odd pairs. Positive means lower elapsed time. Report every signed pair,
inclusive quartiles and absolute A/A spread. Keep all results. Treat
noise above 5%, unequal work or a missing trace as inconclusive. An
observer can support timing comparisons only with complete coverage,
no answer changes, at most 5% median loss and lower quartile at least
−10% in every cell. Otherwise restrict it to diagnosis. Do not start
a live adapter based on noisy timing or incomplete correctness.
