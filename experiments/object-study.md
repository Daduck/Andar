# 5b | Object requests and service across databases

## Decision and scope

The [stock control](pressure-results.md) kept hot pages resident during
fixed reports but left high-load queueing open. Test whether batching
and scheduling remote reads could justify a later client. This is a
synthetic discrete-event model. It makes no claim about SQL, real
networks, provider prices, device I/O, CPU time or physical RAM savings.
Keep Rust, snapshots and worker admission unchanged.

* H1. Grouping a sequential report into 128 KiB ranges lowers GET cost
  relative to 8 KiB points. Sparse reports may waste transfer bytes.
* H2. Skipping report admission preserves hot lookups but may sacrifice
  useful reuse on a second pass.
* H3. A bounded preference for lookups reduces the worst database's p99
  without missing the report limit. Saturation or a stalled in-flight
  transfer may defeat scheduling.
* H4. Retry improves completion under faults at a price. Failed work
  must stay visible even when the remaining responses look fast.

## Frozen input

Use seeds 51001–51005. Rotate role IDs by one position per seed. In each
43 s input issue one lookup per ms, exactly 1,000/s across 10, 100 or
1,000 databases. The first 10 s warm the empty cache and the next five
establish baseline. Issue 32 bursts of 128 report pages every 250 ms
starting at second 15. End exposure at second 23, allow 20 s of after
traffic and drain every outstanding request. Keep arrivals fixed even
when queues grow. The report owner has a separate relation. No scan
knowledge reaches point reads.

Allocate 40% of requests to a tiny 32-page database, 20%, 15% and 10%
to three busy databases with 128, 256 and 512 hot pages, and 5% to a
16-page sleeper during the first second and from second 19 onward.
Redirect its inactive slots to the tiny tenant. Spread the last 10%
round-robin over the rest, including the report owner, with 8 hot pages
each. Draw hot pages 90% of the time and otherwise use a separate
4,096-page cold region. Use a fixed integer generator. Shift moves
the hot region at second 15. Uniform samples 4,096 pages. Repeat cycles
the report over 1,024 pages. Sparse uses every eighth page. Preserve
database, relation and block in all cache and in-flight identities.

## Resource and service model

Model a shared LRU with 16 MiB for 8,192-byte pages plus 64 bytes of
metadata per slot. Reserve another 16 MiB for up to 16 simultaneous
1 MiB transfers at all depths. These are modeled payload and metadata
allowances. Input, queue descriptors, observers and Python memory are
outside this comparison. No uncharged prefetch cache. A hit takes 50 µs.
A miss joins an existing page fetch or queues a GET. Only demanded pages
enter the cache on verified completion. Group report misses within a
single burst and aligned range. Transfer the whole range including gaps.
Charge wire bytes once per response. Count useful source bytes once for
each distinct demanded page delivered by that fetch. Include warmup,
drain and retries in total cost.

Use integer µs. A lane covers dispatch through verification. Each GET
waits a fixed first-byte latency, then uses one shared FIFO link in
ready order, rounding transfer time up to a µs. A returned response
costs 50 µs to verify. Baseline is 25 ms and 64 MiB/s. Use FIFO dispatch
except in the preference arm, which dispatches up to eight point jobs
before a waiting report job. No preemption. Charge queue time from
intended arrival. The attempt deadline is 2 s from dispatch. Delayed
responses time out with zero bytes, truncated ones transfer half and
missing ones none. Corrupt and stale responses cost full bytes. Reject
all five kinds before admission. Requeue a retry at the back. Keep the
same keyed fault draw for the same object range, burst or point arrival,
seed and attempt. Release all followers on terminal failure.

Price v1 is hypothetical, 1,000 units per attempted GET plus 10 per
transferred KiB, including rejected responses. Also reprice at 100 and
10,000 per GET. Report total units per complete trace and units per
useful source MiB. Never award a saving for incomplete work. Stop a
member before exceeding 150,000 GETs, 2 GiB transferred or 200 million
v1 units. Limit the whole local study to 1 GiB of journals, four hours
of execution and one foreground process. Keep failures. Do not retry
a valid receipt. No cloud requests or credentials.

## Matrix and verdicts

Use lookup-only and point-report controls for each profile. Compare
128 KiB FIFO, then bypass at 128 KiB, then bypass with bounded preference.
Use an identical warmup and fresh caches per member. Run all three
population sizes at depths 1 and 16. At 100 databases and depth 16
change one factor at a time. Include shift, uniform, repeat, sparse,
first-byte delays 5, 10, 50 and 100 ms, bandwidth 16 and 256 MiB/s,
depth 4, cache 0, 8 and 32 MiB, and fault rates 1% and 5% with one
retry. Also run 5% with zero and two retries. Sweep 32, 512 and
1,024 KiB alongside the point and 128 KiB arms in both dense and sparse
default cases. Alternate arm order by seed. Check identical A/A outputs
before each profile. Use zero tolerance on deterministic results. No
wall-clock inference. Publish five paired improvements and inclusive
quartiles using the [comparison protocol](README.md#comparison-protocol).

Report successful exposure completions by finish time, p99 by scheduled
arrival and nearest rank. Show offers, misses, rereads, throughput and
failures per database. Mark p99 below 200 successes inconclusive.
Include tiny and sleeper explicitly, and identify the worst eligible
relative p99 and rate loss within each seed. Keep sparse databases in
completion and failure checks. Measure recovery from actual report
completion against the same three consecutive one-second windows of
the paired no-report control. Require at least 100 successful arrivals
per window on each side, at most 5% p99 loss and at most 5% rate loss.
Record censored and sparse results separately. An unfinished report
cannot recover. Also report aggregate recovery.

Primary reference is the same profile's point report. Positive means
improvement. A useful lead needs at least 20% lower median total cost
and an entirely positive IQR, every report complete within 12 s from
first burst, and no active database losing over 5% p99 or throughput
in any pair. Check interference separately against no report. A failed
lookup, unresolved service or increased transfer excludes a broad
recommendation. Keep the existing 20% byte target separate. No policy
promotion or remote deployment from a model.
