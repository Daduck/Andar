# 0003 · Storage architecture under evaluation

**Status** · The boundaries below are accepted. The proposed designs and
experiments remain open. See [milestones 4–7](../../PLAN.md#storage-research).

An accepted decision is a constraint until reviewed. A proposed design is a
candidate for implementation. An experiment tests a hypothesis and may be
retired. Record any adoption in a subsequent decision with evidence, costs,
rejected alternatives and a rollback path.

## Accepted boundaries

- PostgreSQL remains authoritative for SQL and its own storage. Compare
  against a pinned stock PostgreSQL 19 build under [memory pressure](../../bench/postgres/README.md#pressure-control)
  before claiming a benefit over its buffers or the host page cache.
- Keep the synchronous, standard-library-only Rust core with
  `#![forbid(unsafe_code)]` as a portable reference. Keep the evaluator
  independent of candidate code. Isolate experimental backends.
- Preserve the [v1 snapshot](0002-snapshot.md) and its reader. Keep the
  source immutable and authoritative for the lab. A cache can be discarded
  without losing the source. Never feed an active data directory to a reader.
- Keep common [measurement rules](../../experiments/README.md#comparison-protocol)
  across experiments. Report storage traffic and service quality separately.

## Proposed read path

A RAM cache backed by local NVMe and immutable objects could reduce remote
requests when active data fits locally. It could also duplicate pages, increase
write traffic and destabilize tail latency. Compare the following on the same
trace and record the space used by every copy.

| Variant | What it tests |
|---|---|
| Source alone | Cost without an AndarDB cache |
| RAM over source | Benefit from retaining frequently used pages |
| RAM over ephemeral NVMe over source | Additional benefit of a bounded local disk tier |

Hold RAM and NVMe limits explicit and separate. Publish both limits and
effective capacities. When adding a tier, report the extra resource and its
marginal effect. Compare policies under the same limits. Test inclusive
placement and scan bypass independently. A repeated scan may justify caching.

Start with a local model. Only build a separate synchronous range client
if the model justifies one. Test request deadlines, retry limits, short or
corrupt reads, stale objects and failure of a shared fetch. Release all
waiters and fail explicitly if no verified copy exists. Start caches empty.
External trials are opt-in, budgeted and separate from CI. Retain the local
source throughout the pilot.

## Layout and manifest

[0018](0018-immutable-segments.md) records the experimental implementation
of this proposal and the decision to keep the default format.

**Proposed** · Reserve `ANDARP02` for an independent immutable format if
measurements justify it. Bind a logical page to a source cluster, snapshot
generation, tablespace, database, physical relation identifier, fork and
block. A physical address can be reused. A generation alone is insufficient
across unrelated clusters.

A versioned manifest would map that identity to an immutable segment version,
offset, stored and decoded lengths, codec and integrity check. Pin one
manifest generation per reader. Stage new segments, verify them, then publish
the complete manifest. Simulate interruption at each step. Readers must see
one complete generation or receive an explicit error. Keep the previous
generation and original source for rollback.

**Experimental** · Sweep segment sizes of 256 KiB and 1, 4, 16 and 64 MiB.
Start with uncompressed 8 KiB pages, per-page checks and optional segment
checks. Measure useful versus transferred bytes, index space, request count,
CPU and point latency. Test 4 KiB alignment as one option. Check the actual
buffer address, offset and length requirements for each Linux filesystem
before attempting [direct I/O](https://man7.org/linux/man-pages/man2/open.2.html).
Record unsupported or buffered fallback paths separately. The current CLI
label `direct` means uncached **buffered** access.

## PostgreSQL integration

Every step is conditional. The offline checks do not require a remote backend
or a particular segment format.

| Step | Evidence before proceeding |
|---|---|
| 7a · Frozen pages | Export a cleanly shut-down synthetic cluster. Check every exported page against that exact generation, including after reopening. |
| 7b · Observed reads | Identify a feasible observation point in the pinned source. Establish coverage of synchronous, asynchronous and vectored reads, quantify overhead and replay offline. Document which shared-buffer hits are invisible. |
| 7c · Forwarding | Compare the unchanged server with a pass-through adapter under the same SQL load. A separate Unix domain socket server could share one cache across backends. Measure serialization, copies, queueing and failure isolation. |
| 7d · Shadow reads | PostgreSQL supplies every answer. Verify all comparable reads byte for byte. Count changed generations, ineligible pages, failures, retries, fallbacks and unmatched reads separately. Report coverage against all observed requests. |
| 7e · Review | Require complete coverage of the declared frozen subset, zero mismatches, SQL oracle agreement and reviewed handling of mutation, invalidation and fallback. Stay in shadow mode if evidence is incomplete. |

A SQL [read-only transaction](https://www.postgresql.org/docs/19/sql-set-transaction.html)
does not freeze physical pages. PostgreSQL may [set hint bits](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/access/heap/heapam_visibility.c).
Account for rewrites, truncation, page reuse and concurrent readers. An extension
hook remains a hypothesis until 7b demonstrates coverage. Evaluate a narrow
instrumented test build only if necessary.

## Deferred work

- Revisit variable-size compression or Zstd only after accounting for overflow
  and metadata in the [fixed-slot loss](../../experiments/first-results.md#isolated-compression-test).
- Evaluate async I/O if measured waiting or thread contention dominates.
  Consider FFI or shared memory only if forwarding costs justify the risk.
- Persistent NVMe recovery requires crash-tested generation and index
  validation. Write ownership requires a separate WAL, durability, backup
  and recovery design. Neither is part of the current roadmap.
