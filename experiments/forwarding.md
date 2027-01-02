# 7c and 7d · Proposed observation boundaries

Status: [metadata forwarding](observer-forward.md#decision-after-the-replacement)
stopped twice. The separate [physical gate](forward-units.md#physical-result)
did not qualify. A [new four-unit study](forward-confirmation.md#physical-result)
passed all eight metadata checks. The byte hooks below remain a source review only.
The [cost gate](observer-cost.md) and
[adapter decision](../docs/decisions/0016-range-observer.md) still
apply. The [offline exercise](observer-transport.md) did not observe
live buffer contents. PostgreSQL owns all SQL answers and storage.

## Where the bytes are available

Review the [pinned 19.0 archive](observer-study.md#build-and-isolation)
before instrumentation. Line numbers refer to the unmodified files
under `src/backend/storage`. The current instrumenter checks the AIO
and storage manager source hashes. The SHA-256 of `buffer/bufmgr.c`
in the same archive is
`aa148706a59425aa3186d4df482f959d42f6f55d2cf75daaece70aa4694f06fb`.

| Path | What to keep | What to avoid |
|---|---|---|
| `aio/aio.c:528–549` | Owner, handle, generation and terminal outcome after the shared callback | Waiting for a reader inside the completion critical section |
| `buffer/bufmgr.c:8758–8783` | Per-buffer offset and valid prefix on a short read | Assuming the entire request completed |
| `buffer/bufmgr.c:8580–8706` | For an eligible shared page, copy after successful verification and before accessibility is revoked or I/O is terminated | Retaining a buffer address for later use |
| `smgr/smgr.c:721–728` | On a normal synchronous return, copy the returned blocks before control returns to the caller | Inferring an asynchronous handle from the configured method |

The current A2 end event runs after the shared callback. The callback
can already have marked a buffer valid and terminated its I/O. The
event establishes the outcome but cannot by itself prove what bytes
were available at completion. Moving that event earlier would lose
the final outcome. Keep the two records and join by request identity
and page offset. The handle generation distinguishes handle reuse.
It does not establish a relation or snapshot generation.

## Proposed experiment

1. **7c, metadata only.** Keep the isolated source build. Forward
   bounded range requests to a private peer while allowing the
   original read to proceed. No peer can supply or modify a PostgreSQL
   page. Do not wait, allocate, open a connection or perform a retry in
   the completion callback. Initialize resources outside the critical
   section. If capacity runs out, record loss and fail qualification.
   Preserve the request and outcome trace even if the peer fails.
2. **Measure the cost.** Use the [same stock controls](observer-cost.md#before-timing).
   Measure end-to-end SQL separately from serialization time, bytes
   copied, queue residence, occupancy, dropped records, worker CPU and
   peer CPU. Count the peer inside the resource budget. Record whether
   it keeps up with the workload. A consumer that only catches up
   after shutdown cannot establish live service capacity. Exercise
   refusal, delayed reads and peer termination separately. Require
   unchanged answers and successful subsequent queries in each case.
3. **7d, immutable subset only.** Associate verified copies with
   completed ranges. Reject failed, zeroed, checksum-ignored,
   discarded and unverified buffers. Request only the completed
   prefix from the frozen reader. Compare every byte, track each
   retry and never substitute returned bytes into PostgreSQL.
   Classify advice and shared-buffer hits separately. Retain all
   errors, missing replies and eligibility exclusions in the report.
4. **Mutation control.** The [closed export exercise](observer-publication.md)
   tested known writer steps offline. In a separate disposable fixture, introduce
   an update, a rewrite, truncation and reuse. Invalidate the affected
   generation before accepting another comparison. Demonstrate that
   an old reply cannot match after switching away and back. A reusable
   physical address, read-only SQL transaction or identical final
   export cannot prove absence of an intervening change. Without a
   reliable publication signal, mark the comparison unresolved.

Before running either stage register the exact workload, resources,
failure cases and decision rule. Keep measurement journals private.
A successful experiment would still leave [7e](../docs/decisions/0003-tiered-roadmap.md#postgresql-integration)
and all writable database support open.

## Offline segment check

Use only the four closed A1 correctness journals from the
[binary capture](observer-binary.md#reproduce). No server runs in this
check. The original fixture has a 222-page heap and its integer index.
The export is the byte reference. Test whether the [6a reader](segments.md)
can reproduce each completed range with the full physical identity,
including the publication epoch. Keep the 256 KiB segments fixed to
exercise boundaries. Limit the child to 8,192 input pages, 16,384
requests, 16 MiB of returned payload and 60 seconds per cell.

```sh
cargo build --locked --release --example frozen --example segment_shadow
python -m lab.shadow_segments runs/capture
```

Repeat the last command and compare the entire output. Recheck the
journal receipts, query and fault outcomes, request/completion pairs
and export generation. Omit setup. Count advice and failed operations
separately. Compare exactly the completed prefix of a partial operation,
track outstanding blocks and require their later completion. Count an
injected cancellation with successful storage completion as completed
I/O even when SQL was cancelled. Keep shared hits outside the storage
request denominator.

Before each cell, publish the export, switch to another generation with
a reused address and restore the original. Require rejection of the old
epoch even with the original identity and bytes, as well as a foreign
cluster, another generation, a wrong fork, an overrun and a 17-page
request. Require an empty payload for each rejection. Check sequence,
cluster, generation, epoch, status, length and all bytes on every reply.
Fail the cell on a mismatch, reader error, missing or extra reply.
No fallback or unverified response can contribute to successful coverage.

These are immutable exports with an explicit publisher. They cannot
detect an unannounced mutation or establish that a live PostgreSQL
buffer was eligible. Live 7d still requires the separate forwarding
decision and mutation control above.

## Offline segment result

At `d697fa5` two independent invocations on the same closed exports
produced byte-identical reports. The four cells covered 1,690 observed
requests. Of these, 64 were advisory and four failed without returning
data. All 1,622 data-bearing completions matched, including two partial
completions and the subsequent two retried pages. Four cancellation
injections had successful storage completions. The warm query plans
also reported 900 shared hits outside the request count.

| Method | Limit | Completed ranges | Compared pages |
|---|---:|---:|---:|
| sync | 8 KiB | 692 | 692 |
| sync | 128 KiB | 119 | 1,138 |
| worker | 8 KiB | 692 | 692 |
| worker | 128 KiB | 119 | 1,138 |

All 3,660 pages matched. No data replies were unmatched, stale or
damaged. All 24 deliberately invalid controls were rejected, including
four old epochs after rollback. These controls are separate from trace
coverage. The fixture has no live mutation detection or serving fallback.
These counts concern the original small fixture only.

## Offline fault exercise

Before another live decision, test fail-closed attribution for a small
synthetic ANDARP02 publication. No SQL, database directory, timing
comparison or network. One temporary directory, at most five 64-page
generations, 16 simultaneous Rust readers, 16 pages per request and
one bounded reply per reader. Compare owned copies only. Never return
a shadow payload to the primary. Use a ten-second cooperative deadline
and a 60-second external timeout per run. Do not retry a timeout.

Require 16 matching cross-segment replies after concurrent requests.
Check successful partial prefix and retry separately. A mismatch,
late, truncated, misattributed, missing or failed reply must contribute
zero matched pages. Reject unverified input and missing publication
evidence. Test reader disconnect and fresh session, an update, rewrite,
truncation, reuse and rollback across outstanding reads. Reject stale
work even after the bytes return. Check corruption using a disposable
copy. Keep all fault outcomes separate from coverage. Compare complete
reports on Windows and ARM64 before relying on this offline exercise.
Only a future decision after the full forwarding gate could authorize
live buffer access.

Use a fresh path for the disposable fixture. The example deliberately
damages its last copy and removes the private publication pointer.
Each output token is the actual disposition of an asserted check.

```sh
cargo build --offline --locked --release --example shadow_session
python -c "import subprocess as s; s.run(['target/release/examples/shadow_session', 'runs/offline-fixture'], check=True, timeout=60)"
```

## Offline fault result

At `b8d3da1` Windows and ARM64 produced identical disposition logs
(SHA-256 `430d4ed14962d3669d353b80337dbb1929da63875f7a1d67aaf6e26970cf00a5`).
All 16 cross-segment requests matched 256 pages. The two-page prefix,
two-page retry and two fresh four-page checks after reconnect and
rollback brought the positive controls to 268 pages. Five pending
requests failed the publication check. Two replies had the wrong
identity. Disconnection, expiry, unverified input, changed bytes,
truncation, reader failure and missing publication evidence were
distinguished and excluded. The initial development check kept the
channel sender alive until timeout. Explicitly dropping the sender
made the disconnect case distinct from deadline expiry.

This exercise uses bounded in-process channels, an explicit synthetic
publisher and a reopened reader. It cannot certify PostgreSQL buffer
lifetime, observe unannounced changes, measure live fallback rates or
validate a database restart. PostgreSQL still supplies every answer.

## Offline handoff registration

Can an observer retain the verified prefix after its source buffer
is reused, while bounding memory and refusing a stalled consumer?
Compare an owned copy against the original deterministic page pattern
and a deliberately overwritten input. This is a correctness and byte
accounting exercise. It makes no latency claim.

Use the same closed synthetic fixture and deadline as the fault
exercise. Use a single producer and consumer with a two-entry queue,
16 pages per entry at most. Try a full cross-segment completion and a
partial completion of two out of four requested pages. Overwrite both
sources immediately. Compare the unrelated retry separately. A full
queue must reject another eligible completion without waiting. Reject
advice, failed, discarded, zeroed, checksum-ignored and unverified
input, invalid lengths, empty prefixes and ranges over 16 pages before
copying. Test consumer loss and fresh use after reconnect. Account for
attempted, copied, queued, rejected and matched pages separately.
Include a deliberately stalled reply whose sender survives the deadline.
Count no late reply as a success. Require equal disposition and byte
counts across the controller and ARM64, keeping live traffic disabled.

Bound queued payload to 256 KiB and one transient producer copy to
128 KiB. Report those separately from in-flight consumer and reader
payloads, allocator overhead and the original source. No network,
extension, signal handler or PostgreSQL file is involved.

## Offline handoff result

At `d0c04b4` append `--handoff` to the synthetic example command
above, using a fresh directory. On Windows and ARM64 the standard
output was unchanged without the flag. The extended runs agreed at
SHA-256 `6baee643f561b3d7abf266b620444f7fe76f236a3686eeb2b6742d7fc41e096d`.

All 12 invalid events were rejected before allocation. The five
eligible submissions copied 24 pages (192 KiB). Only 20 were queued
and compared (160 KiB), including the exact two-page prefix and the
two-page retry on a new channel. Two pages each were copied before
discovering a full queue and a closed receiver. Those four copies cost
32 KiB without increasing coverage. Both overwritten sources stayed
overwritten. The held sender outlived a 10 ms deadline and could not
deliver to the expired receiver.

The exercised queue peaked at 18 pages (144 KiB). A consumer can own
another 128 KiB plus up to 128 KiB of reply bytes. With the queue and
a producer this gives a 640 KiB payload ceiling for one such channel
and one active consumer. This excludes fixture creation, reader
internals, allocator overhead, scratch buffers and primary pages.
A nonblocking enqueue can still pay for allocation and a full copy.
A live design would need measured CPU, memory, drop rates and SQL
impact. This fixture cannot establish any of them.

## Shadow copy volume

Use `python -m bench.observer.shadow_volume runs/confirmation.json`
on an independently verified, complete forwarding report. This
post hoc calculation does not change any cost verdict. It asks how
many bytes a design would handle if it copied every timed mapped
heap completion exactly once. Count completed pages from width
histograms and reconcile them with the executor's reads. Count
repeat reads again, exclude shared hits, and separate scans 1–8.
Exclude stock, planning, warmup, final answer checks and fault probes.
Keep the largest actual completion separate from the configured limit.

The result gives the payload for one proposed copy. It cannot
establish eligibility, physical device I/O, concurrent queue demand,
bandwidth achieved, byte equality or latency. A live implementation
also needs space for identity, pending outcomes, replies and loss
accounting.

### Estimate from 7c.3

At `941b437` both reviewers produced the same LF-terminated volume
report with SHA-256
`ac7c9ac7aadcdaaf888baeb93df67c87c7845aa7e0658758b89d1c4dd06c8bb8`.
Across 1,280 instrumented scans, 3,551,470 completed ranges cover
5,326,080 pages. The first eight scans of each member account for
1,392,960 reads, the remaining 24 for 3,933,120. Another 337,920
shared hits provide no copy. Maximum completions were one page at
8 KiB and three at 128 KiB. One copy would move 43,631,247,360 bytes
(40.63 GiB). This cumulative volume cannot size a queue on its own.

### Batch retention question

Test one specific design offline. Suppose a page is copied before
its A2 end record, and remains resident until the entire metadata
batch containing that record is acknowledged. Use the actual 7c.3
batch boundaries and all timed mapped heap completions. Reconcile
every range and page with the width counts and every batch with
the relay. Keep the existing 256 KiB queued payload budget from the
handoff exercise, equivalent to 32 pages. Require zero batches above
32 pages on both offline reviewers to retain this design for review.
No change to the original SQL decision.

Count only pages ending in the same transmitted batch. All those
slots have been published before transmission. Other pending
requests, intervals between batches, planning, warmup and the final
answer can require more space. A changed batching policy could give
different results. This is a lower bound for this particular replay,
not a runtime prediction. No page bytes are collected.

For this check add `--matrix runs/matrix` to the volume command.
Use the same verified report and unit tree. The recount checks the
report's unit digests, original journal checksums, publication tickets,
relay progress, scan markers, completion histograms and batch totals.
Each row reports `peak` in pages and `above_32` in batches.

### Retention result

At `b9ce501` the controller and ARM64 verifier reproduced the same
LF-terminated report, SHA-256
`32c98b21f62baeb126b9c87d5d5922975012f0468f5ac03620cf62f8a0ab2dd5`.

| Unit | Profile | Batches | Above 32 pages | Maximum pages |
|---|---|---:|---:|---:|
| sync-8 | stream | 6,774 | 6,347 | 128 |
| sync-8 | cold | 7,759 | 7,281 | 128 |
| sync-128 | stream | 5,835 | 5,473 | 348 |
| sync-128 | cold | 6,484 | 6,095 | 357 |
| worker-8 | stream | 9,213 | 8,664 | 129 |
| worker-8 | cold | 10,648 | 10,045 | 130 |
| worker-128 | stream | 14,565 | 13,342 | 72 |
| worker-128 | cold | 16,073 | 14,761 | 87 |

All eight profiles exceeded the budget. The peak was 357 pages
(2,856 KiB). Of 77,351 batches, 72,008 (93.09%) held more than
32 pages under this rule. Reject retaining payload until the metadata
echo. This models one release rule on the observed batch boundaries.
It estimates neither lost pages nor observed memory use. See
[the live decision](../docs/decisions/0020-shadow-admission.md).

## Offline independent release protocol

Can a producer reserve capacity before copying and release a completed
range while an older range is still waiting? The [first handoff](#offline-handoff-result)
copied four pages that never entered the queue. The [live decision](../docs/decisions/0020-shadow-admission.md)
also rules out using the metadata echo to release a page.

Use the same disposable fixture, build, deadlines and two native
reviewers as the [fault exercise](#offline-fault-result). Model a
single owner of two preallocated 16-page slots (256 KiB payload).
Permit no file access, allocation or waiting on the prefix copy path.
Keep the source and allocating synthetic reader outside the slot
budget. Do not start SQL or claim a live buffer lifetime.

Bind each event to its publication, session, increasing request number,
handle generation and physical range. Check both arrival orders for a
verified prefix and a successful terminal count. Require exact agreement
before comparing. Overwrite source buffers immediately. Fill both slots,
refuse a third range without copying, release the newer range and reuse
its slot while the first is stalled. Check short reads and the retry
at the next block. Drop a stalled session explicitly on disconnect.

Reject duplicate or unrelated events, stale replies after reuse,
contradictory counts, failure, unverified bytes, mutation, expiry,
rollback and missing publication evidence. Require zero false matches,
no leaked reservations and identical deterministic reports. Count peak
reserved payload, refusals, copied pages, losses and matches separately.
Report process CPU for the whole example including setup as a diagnostic
on each machine. It cannot measure callback CPU or qualify a live queue.

## Independent release result

At `3d9f2a3` run the [single-owner example](../crates/andar-core/examples/shadow_session/slots.rs)
in a fresh directory after the locked release build above.

```sh
python -c "import subprocess as s; s.run(['target/release/examples/shadow_session', 'runs/offline-slots', '--slots'], check=True, timeout=60)"
```

Windows x86-64 and macOS ARM64 produced identical output, SHA-256
`dfc72891adea6eab09f54a285cbdd02b94613afa22f5b46265417d968c86c2bd`
including the final LF. Both earlier example reports were unchanged.

- The two reserved buffers peaked at 262,144 payload bytes. The third
  reservation failed before copying. The copy count stayed at 18 pages.
- A two-page prefix and its two-page retry matched while the older
  16-page request was still stalled. A separate 16-page read matched
  after reconnect. The source buffers were overwritten after copying.
- Across all injections, 58 pages were copied and 20 matched. Twelve
  admitted ranges failed or were abandoned. The capacity refusal is
  separate. No stale event completed a newer request. No slots remained
  occupied after rollback and loss of the publication pointer.

For the single process including fixture creation, Windows reported
46.875 ms of user plus kernel CPU via GetProcessTimes. macOS reported
28.889 ms user plus system CPU from child resource accounting. These
are coarse diagnostics for different hosts. No speed claim follows.

The example uses a deterministic event order and an explicit timeout
event. It models loss of a session by discarding its outstanding work.
It does not kill a database process, provide concurrent admission or
test a PostgreSQL callback. The allocating reader and response run
outside the copy path. A slot consumes 128 KiB even for a single page.
This test cannot establish coverage under load. [Live comparisons remain blocked](../docs/decisions/0020-shadow-admission.md).
