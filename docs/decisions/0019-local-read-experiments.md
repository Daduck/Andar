# 0019. Keep experimental file readers opt-in

Status: accepted for experiments.

## Context

The [segment trial](../../experiments/segments.md#result) reduced range
calls but regressed local latency. [Handle reuse](../../experiments/handle-study.md)
isolates open costs at fixed layout. The [tier trial](../../experiments/tier-study.md)
asks whether paying for a second copy saves reads from the source.

## Decision

Keep ANDARP01 and existing read defaults. Neither experiment authorizes
migration, publication or live PostgreSQL reads.

- A segment snapshot may own up to 64 open files. Direct mapping bounds
  descriptors, including replacement. One slot lock covers selection
  and positioned I/O. A collision sacrifices parallelism. Publication
  still selects one immutable generation. Rollback opens a new snapshot.
  Do not mutate, replace or collect files pinned by readers.
- Retain per-page verification. Reusing an open file pins the file object,
  so a directory entry replaced behind the reader need not be observed.
  The immutable directory contract remains necessary. An open handle
  cannot establish freshness or protect against an adversary.
- Keep the two-tier reader separate from format experiments. It opens
  one v1 snapshot and an optional newly created, fixed-offset scratch
  file. The in-memory directory owns the expected check for each slot.
  A cache error drops the file tier. Never repair the source from a copy.
  Never reuse a previous cache index, even at the same path.
- Retain per-key coalescing, a bounded leader pool, explicit failures
  and independent follower deadlines. The disk mutex serializes local
  cache I/O. The accounting study makes no scaling claim.

## Alternatives and next decision

One global handle or an unbounded process-wide file table either
serializes unrelated reads or makes resource ownership unclear. Small
direct maps can regress sharply. Before a default change, compare a
different collision strategy with a fixed descriptor cap and include
hot-range p99. Keep [0018](0018-immutable-segments.md) in force.

A persistent disk cache would require a recovery and invalidation
protocol. The extra local writes and duplicate payload need a measured
benefit against RAM plus buffered reads. The file trial only verifies
logical accounting. A device or latency trial needs its own registration,
a defensible source-cost model and a real write limit.
