# 0022 - Qualify one offline load and keep live copies disabled

Accepted after 7d.4. **No go for 7d.5.** The PostgreSQL experiments
used metadata and stopped snapshots only. No live page comparison,
read substitution or migration. Keep all SQL, writes, transaction
state, WAL and recovery with PostgreSQL. Do not start the live VM.

## Reopening audit

| Requirement from [0021](0021-live-shadow-review.md) | Evidence | Decision |
|---|---|---|
| Bounded coverage | [15/15](../../experiments/scheduled-shadow.md#normal-coverage) at 20,000 ranges/s, shared 4 MiB and two consumers | Pass for this synthetic envelope only |
| Rejection under pressure | [All offers](../../experiments/scheduled-shadow.md#overload-and-fairness) reconciled, including stalls | Pass offline. No throughput promotion |
| Independent verification | Two architectures reproduced model, native and database reports | Pass for recorded inputs |
| Verified window | [Both methods](../../experiments/scheduled-shadow.md#verification-window) ordered eligibility before release and terminal status | Metadata only. Atomic interprocess ownership remains open |
| Immutable publication | [SHARE failed](../../experiments/scheduled-shadow.md#source-challenges). EXCLUSIVE survived four writer checks and a tuple lock | No proven fence for hints, loss of holder or recovery |
| Peer failure and deactivation | Disabled diagnostic emitted no records and preserved the sum. Offline peer loss reclaimed leases | No live shared queue or peer failure proof |
| SQL cost | [7c.3](../../experiments/forward-confirmation.md#sql-decision) qualified metadata | No byte-copy budget demonstrated |

## Source and ordering constraints

On the reviewed 19.0 source, execution of synchronous AIO and worker
AIO converges at shared completion. Keep the candidate point described
in [0021](0021-live-shadow-review.md#where-an-owned-copy-would-have-to-start).
Exclude direct unverified smgr reads, temporary relations, other
forks, unknown modes, damaged pages and uncompleted offsets. A successful
SQL sum can conceal a checksum failure. Revalidate physical address,
offset, publisher epoch, session and handle generation against the
terminal outcome. Do not hold a pointer past verification. A process
local queue cannot join all callbacks. A shared implementation must
bound metadata separately from 4 MiB of payload, reject immediately
on exhaustion, and recover reservations after abnormal process exit
without waiting or allocating in the critical section.

A closed export can identify the oracle. It cannot police a running
heap. The ordinary storage manager opens the segment read-write
(`src/backend/storage/smgr/md.c`, open flags around 179). SQL read-only
does not prevent hint writes. Visibility code in
`src/backend/access/heap/heapam_visibility.c` may set hints under
a read lock. `BufferFinishSetHintBits` in `storage/buffer/bufmgr.c`
can mark dirty after the change. A checkpoint can persist that change.
A later dirty notification or relfilenumber alone is too late.
Autovacuum was disabled for the experiments. This is no proof about
other writers, cleanup, WAL replay, new connections or a lost lock.

## Alternatives and next step

Reject replacing the writer guarantee with file permissions, SHARE,
read-only SQL or snapshot equality. Retain the frozen one-page heap
under EXCLUSIVE as an experimental candidate. Before any new live
review, bind a fresh publication to the lifetime of the lock and
ensure all observers stop accepting replies before any lock release
or recovery. Require refusal on unknown state. Exercise unexpected
holder death with pending replies, incompatible row locks, rollbacks,
address reuse and a forced hint path. Demonstrate a process-shared
handoff on synthetic bytes and bound cleanup on crash. Keep this
separate from any database callback until a new affirmative decision.

A later pilot must retain the original stock reference, a separate
fully disabled mode, one reader first, [schedule B](../../experiments/quiet-window.md#validation),
the [eight SQL gates](../../experiments/forward-confirmation.md#sql-decision)
and identical SQL results and page profiles despite peer failure.
Test costs separately from faults. Any missing coverage, unknown
change or invalid byte stops the exercise. No larger buffer can waive
these requirements.
