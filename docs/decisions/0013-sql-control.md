# 0013 | Test the stock server before changing storage

Accepted for [5a](../../experiments/pressure-study.md). The
[two-host results](../../experiments/pressure-results.md) retain this
boundary. Investigate multi-database cost before adapter work.

## Context

The [file experiment](../../experiments/sustained-results.md) saved
repeat bytes without consistently protecting lookup p99. Its shared
calibration changed decisions. The [first SQL check](../../bench/postgres/README.md)
had a resident scan. Neither tells us how much interference survives
the stock server's bulk access strategy and Linux caching.

## Decision

Keep Rust as the engine reference and test PostgreSQL 19.0 separately.
Use native image children of one pinned index. Run fresh isolated
clusters, fixed arrival rates and equal report counts per comparison.
Measure the actual report intervals and the delay until three consecutive
seconds recover. Check PostgreSQL reads against Linux refaults, stalls
and charged block traffic. Keep underlying physical I/O unknown.

Each eligible machine runs its own preflight, noise controls, comparisons
and reserved seeds. A pair stays on one computer. A host can finish
without waiting for a peer. The [E7 study](../../experiments/scale-results.md)
found 30% more sustained throughput with a third worker but a 7.78% loss
on short fixed batches. Even with the prior 31.5% control cost, retaining
local controls matters more than maximizing campaign count.

Keep the [SQL operator workflow](../../experiments/pressure-run.md)
separate from the private pull queue. The worker needs access to a local
container engine, which a pool assignment must never grant. Admit only
a reviewed schedule. Use the existing physical slot, a per-host receipt
chain and independent replay. The monitor only reads projections.

## Alternatives and limits

A host cache flush would disturb unrelated users. A container cap leaves
the host cache outside the measurement boundary. Varying the report rate
with scan speed would confound interference and completed work, so use
continuous scans only as a diagnostic. More shared buffers, lower I/O
concurrency and more total memory have separate costs. Compare each
with stock, including scan duration and active work. Keep the adapter,
file handle changes and storage tiers conditional on independent evidence.
