# 0015 · Retain buffered v1 and require range observation

Status: accepted for offline research.
The [range decision](0016-range-observer.md) resolves the 7b question below.

## Decisions

* Keep the ordinary Rust reader and file format. The [5c guest study](../../experiments/io-results.md)
  found a benefit from smaller direct requests on one filesystem but
  warm buffered access avoided more guest reads. A device claim requires
  a dedicated measurement with independent attribution. Do not select
  an alignment from one guest or enable O_DIRECT in the core.
* Accept the [frozen fixture](../../experiments/frozen-results.md) as a
  correctness control for 7a. Keep the mapping and padding outside v1.
  A new generation gets a fresh reader. Reject the idea that a clean
  relation copy is a restorable PostgreSQL cluster.
* Keep 7b open. Neither a resident block list nor an operation count can
  serve as a page trace. Preparing the plan reconciled byte totals but
  did not expose block identities. The next controlled comparison is an
  instrumented source build against the same uninstrumented build.
  Require a pinned toolchain and source identity, two-sided request and
  completion records, coverage and overhead evidence.

## What stays conditional

Do not start a pass-through adapter or shadow service until the observer
can explain coverage and losses. Keep the protocol and all authority for
SQL, transactions and crash recovery in PostgreSQL. Moving an entire
writable database would require separate design and approval beyond
[7e](0003-tiered-roadmap.md#postgresql-integration). A 6a layout change
or a 6b tier is independent of the offline correctness work.
