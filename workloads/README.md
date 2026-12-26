# Trace v1

All integers are little endian. Start with ASCII ANDTRC01, then seven u32
fields (generator 1, SplitMix64 ID 1, 8192 bytes, total pages, hot pages,
measured point count, case ID) and the u64 seed. Each record has four u32
fields (zero-based sequence, dataset, relation, block). The separate oracle
stores one u64 per record, packing dataset:16, relation:16 and block:32.
The evaluator regenerates both before replay. Policies see only current keys.

For small, partition 65,536 pages equally between A (1) and B (2), relation 1.
Draw 120,000 A requests with replacement. Use unbiased rejection then modulo
10 and draw uniformly from the first 2,048 pages for 0–8 and the remainder
for 9. The first 20,000 warm the 4,096-slot cache. During measured A requests
25,001–75,000 insert floor(i × 32,768 / 50,000) cumulative sequential B reads
after the ith request in this interval. Case IDs in order from zero:

* alone omits B without changing A
* mixed follows this schedule
* shift moves the hot interval forward by its width after the scan
* uniform samples all of A uniformly without B
* scan reads all of B once from empty

Tiny uses halves of 256 pages, 16 hot, 32 slots and 1,000 measured points
with the same proportions. Seed 42 starts with 13679457532755275413.
Small mixed must yield 100,000 A plus 32,768 B measured accesses.

The [order study](../experiments/order-results.md) replays original,
dispatched and observed lookups for the v1 mixed workload, then replays
interleaved publications at identical capacity. The trace format is unchanged.

## Planned workloads

Keep trace v1 and its golden outputs stable. Version new schedules, identities
and oracles separately. Save each seed, input digest, operation count and
generator version. Never expose future requests, scan labels or answers to
the candidate.

### Policy controls

- Extend the [concurrency protocol](../experiments/README.md#concurrency-diagnosis)
  to each new control.
- Repeat a scan over the same range, alternate ranges, then shuffle the
  same cold blocks. Separate useful reuse from accidental sequentiality.
- Move the active range during and after a scan. Include a small recurring
  hot range inside an otherwise cold scan. Retain the uniform control.

### Many databases

Start with 10 synthetic databases and scale to 100 and 1,000. Include a
small high-frequency tenant, a few busy tenants and many mostly idle ones.
Run identical foreground requests with and without a competing report.
Rotate the busy tenants and the scan owner. Include a small database that
wakes after a long idle period. Record the distribution and resource budget.

Report per-database completions, sample counts, p99, throughput, misses,
rereads and recovery after the scan. Show the largest relative regression
and the smallest active database alongside totals. Mark sparse percentiles
inconclusive. Extend the run within budget if needed. No aggregate gain can
hide a starved database.

### Local object storage model

Run deterministic latency profiles of 5, 10, 25, 50 and 100 ms before
introducing a real service. Vary one factor at a time, including bandwidth,
concurrency, cache size, retries and fault rate. Compare 8 KiB point reads
with grouped ranges of 32, 128, 512 and 1,024 KiB. Count useful bytes,
transferred bytes, GETs, retries, request wait and verification failures.
Use a seeded virtual clock for the first sweep. Separate modeled time from
wall time measured against a local fault-injecting server.

Include delayed, truncated, corrupt, missing and stale responses. Specify
a versioned price model and ceilings on requests, bytes and cost. Compare
cost per completed workload and per useful byte. This experiment needs no
account, new snapshot format or real object store.
