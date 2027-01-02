# 0020 - Keep page copies independent of metadata acknowledgements

Accepted 2027-01-02. Decision for 7d after [0016](0016-range-observer.md#metadata-qualification).

## Decision

**Do not enable live shadow reads with the current adapter.** Keep
the qualified metadata experiment and PostgreSQL's sole authority
over responses. Reject retaining page copies until the batch echo.
Prepare a separate bounded comparison path offline. No live byte
hook, read substitution, write path or change to a user's database.

## Evidence

[7c.3](../../experiments/forward-confirmation.md#physical-result)
passed all eight comparisons. The relay echoed 64-byte records. It
had zero pending records at finish. That does not bound the lifetime
of a page or the cost of copying its contents.

1. [Batch replay](../../experiments/forwarding.md#retention-result)
   exceeds 32 pages in 93.09% of transmitted batches. Even the
   pages ending in one batch can need 2,856 KiB. Expanding the queue
   to this peak would still ignore earlier work and consumer stalls.
   No evidence transfers the SQL cost verdict to such a change.
2. [The observer](../../bench/observer/instrument.py) emits the AIO
   end record after shared completion. A primary buffer may already
   be reusable. Copying at that point can compare unrelated pages.
   Moving the event earlier loses the final outcome. The [offline
   handoff](../../experiments/forwarding.md#offline-handoff-result)
   owns its copy but allocates before it knows the queue is full.
   It cannot run as written in a completion critical section.
3. [Publication epochs](0018-immutable-segments.md) protect a known
   writer. They cannot see an unannounced PostgreSQL change. The
   [mutation fixture](../../experiments/observer-publication.md#result)
   restored a SQL value without restoring the same page. A relation
   address, read-only transaction or reused handle cannot certify
   that a frozen snapshot is still current.

## Alternatives and next decision

Avoid blocking for the peer or fetching from a live data directory.
Replaying a closed export against itself cannot settle live coverage.
The [single-owner replay](../../experiments/forwarding.md#independent-release-result)
verified independent release with two preallocated slots. It leaves
concurrent use, real callback ordering and live coverage open.
A bounded loss is observable. It must disqualify a coverage claim.

Before reconsidering a live experiment, replay interleaved verified
prefixes and final outcomes in both orders. Bind a source publication,
session, request, handle generation, physical address and page offset.
Check the publication again on reply. Test reuse, short reads, duplicate
and late replies, a stalled consumer, crash, rollback and unknown
mutation. Reject unverifiable bytes. Return capacity on every exit.
Measure peak outstanding pages, drops and CPU separately. Keep fault
injection outside the SQL clock.

A new review must identify a safe verified-copy point on each supported
path and an enforceable immutable source or complete invalidation
mechanism. Define coverage, memory and SQL budgets for that exact
isolated fixture. Require a separate build, an off switch and proof
that loss of the peer leaves PostgreSQL answers unchanged.

[Decision 0021](0021-live-shadow-review.md) records the follow-up review.
Concurrent ownership passed offline. Live eligibility remains denied.
