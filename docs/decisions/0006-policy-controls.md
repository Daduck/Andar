# 0006 · Test reorder tolerance and reuse separately

**Retain current defaults.** The [4b findings](../../experiments/policy-results.md)
show that each candidate can reduce interference on cold scans and both
lose on useful repeated access. Keep them as reviewed experiments.

## Original hypothesis

The [4a replay](../../experiments/order-results.md)
implicates lookup order. It also shows substantial probe cost. The next
experiment needs a repeatable disturbance and independent timing without probes.

Keep the exact detector, LRU and CLOCK intact. Compare two alternatives.

- **window-32** remembers distinct blocks in a trailing bitmap per hashed
  stream. Eight distinct blocks within 32 pages indicate a possible scan.
  This tolerates local disorder without delaying or sorting requests. Gaps,
  collisions and clustered random access can fool it. Bound history to 16
  streams. Count a stream start separately from subsequent resets.
- **resident-2q** uses a FIFO probation queue and a protected LRU. A
  resident second access promotes the page. Prefer a probation victim
  above a quarter of capacity, otherwise prefer protected LRU. Fall back
  if that queue has no unpinned victim. No ghost entries. This simplified
  2Q variant tests reuse without a sequence assumption. Full 2Q would
  recognize nonresident history. S3-FIFO could limit recency updates on
  hits, but introduces frequency counters, reinsertion and a ghost queue.
  Start with two resident queues and an explicit split. Test the cost of
  losing protected capacity and adapting after a hot-range move.

Share the existing arena and pin rules. Charge all arrays, policy state,
indexes and flight buffers. Preserve equal-slot v1 as a regression fixture.
Use a byte cap for the [new study](../../experiments/policy-study.md).
Hold synchronization, page ownership, storage format and I/O strategy
fixed during policy comparisons. [0008](0008-local-search.md) adds
separate LRU engine trials and bounded parameter choices.
Discard a losing candidate by selecting another policy.
