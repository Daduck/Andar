# 0021 - Keep concurrent page comparison offline

Accepted for the 7d.3 review. **No go for live shadow reads.** Retain
[0020](0020-shadow-admission.md) and PostgreSQL authority over reads,
writes, SQL, transactions, WAL and recovery. No database changes, live
capture, peer dependency, read substitution or 7e admission.

## Evidence

[Ownership controls](../../experiments/concurrent-shadow.md#ownership-checks)
passed on synthetic pages. [Native results](../../experiments/concurrent-shadow.md#native-result)
disqualify full coverage even before integration. The locked pool
missed 119,688 of 174,080 pages at 16 producers. More space did not
eliminate refusals in the diagnostic. This workload neither estimates
SQL cost nor measures PostgreSQL arrival times. [7c.3](../../experiments/forward-confirmation.md#physical-result)
only qualified metadata.

## Where an owned copy would have to start

Source review of the PostgreSQL 19.0 tar.bz2 with SHA-256
`a89fd70efbad6a08c7dbed8d4872e3af30170d9e5ca9dc7906523be95b4e692d`.
Paths below are relative to `src/backend/storage`. These are candidate
positions from code inspection. No callback has been installed.

- A direct `smgrreadv` return (`smgr/smgr.c` 721-728) certifies no
  page verification. Exclude this path unless a particular caller
  verifies each page and still owns it. Do not copy here.
- The buffer manager starts a vector read (`buffer/bufmgr.c` 2155).
  Synchronous execution of this operation also uses completion callbacks
  (`aio/aio.c` 455-476 and `aio/aio_io.c` 116-146). Both that path
  and asynchronous execution reach shared completion (`aio/aio.c`
  520-549). A different backend may run it. Do not use owner-private
  pointers, allocate, wait, perform I/O or call a peer in this section.
- `buffer_readv_complete` checks the prior status and offset against the
  actual completed count (`buffer/bufmgr.c` 8758-8783). Only consider
  that successful prefix. In `buffer_readv_complete_one`, after
  `PageIsVerified` succeeds and checksum handling finishes (8648-8663),
  before memory access can be revoked (8669), an eligible page could
  be copied provisionally into an already reserved slot. Exclude invalid,
  zero-on-error, ignored checksum, temp and unknown cases. Fail closed
  on any unaccounted path. By `TerminateBufferIO` (8706) the observer
  must have finished touching the source. It cannot depend on a pin
  or continued exclusive ownership at the later metadata end event.
- Join only owned bytes to the terminal status using publication,
  session, handle generation, request, relation locator, fork, block
  and offset. A short read cannot certify the tail. Require a fresh
  identity for retries. Seal only the verified length consistent with
  final success and the current epoch. Discard unknowns, failures,
  duplicate or late replies. Record SQL cancellation separately.
  The private Rust process does not prove interprocess ordering,
  cleanup on backend death or safe failure inside critical sections.

## Why a frozen SQL fixture is insufficient

An exported immutable segment is a good independent oracle. It cannot
certify that the source remained frozen. Even a visibility check can
set hint bits (`../access/heap/heapam_visibility.c` 83 onward and
`buffer/bufmgr.c` 5850). [Restoring a value](../../experiments/observer-publication.md#result)
left 38 byte differences. A digest before and after cannot exclude an
intervening change and reversal. Neither a read-only transaction nor
a reused physical address or a frozen tuple establishes byte identity.

For a future minimal synthetic, permanent heap main fork, require a
writer fence before publication, a verified closed export and a new
epoch on every admission. Demonstrate prevention or invalidation
**before** every dirtying operation including hints, maintenance,
rewrite, truncate, relation/address reuse, rollback and replay. Abort
the whole comparison on an unknown transition. Recheck the epoch
on admission and seal. Reopen only under a new publication. A stale
snapshot, change detected only after use or notification from just
one known writer cannot implement this fence. Enforcement is unresolved.

## Reopening criteria

First test a fixed arrival schedule offline and reconcile all offers by
width and producer. Require complete coverage on a declared bounded
workload, matched inputs for cost, independent replay and explicit
overload rejection. Demonstrate the copy and publication guarantees
above before another affirmative architecture decision.

Any later pilot needs a separate disposable build with a full off
switch, unchanged stock reference, isolated failure tests including
peer loss, byte and SQL answer equality and identical page profiles.
Start with one small fixture, at most 4 MiB payload and explicitly
budget all additional metadata and shared memory before activation.
Keep [schedule B](../../experiments/quiet-window.md#validation) with
two seconds of quiet. Retain all [SQL gates](../../experiments/forward-confirmation.md#sql-decision)
including stock drift at most 5%, median saving at least -5% and
lower quartile at least -10%. Stop on a gap, changed response,
unverified byte, unknown mutation or budget violation. No fallback
to a larger pool or weaker timing threshold.

[Decision 0022](0022-scheduled-admission.md) records bounded coverage,
the observed callback order and the unresolved source and ownership gates.
