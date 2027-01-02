# Process-shared page experiment (7d.6)

## Registration

At `69a66b1` the [threaded reference](scheduled-shadow.md#normal-coverage)
qualified 15 short synthetic runs. The PostgreSQL worker completed all
222 pages outside the initiating process. Test whether a bounded handoff
can survive that separation. Live bytes remain forbidden under
[0022](../docs/decisions/0022-scheduled-admission.md). Follow the
[execution plan](../docs/7d6-plan.md).

### Ownership and failure

Use a fresh private mapping per generation, a single writer per offer,
a fixed table of 2,048 descriptors and a pool of 512 independently
claimed 8 KiB pages. One reader lane owns each offer. Keep the 7d.4
exact policy. Compare the consequences of private partitions and fixed
slots against the [previous screen](scheduled-shadow.md#frozen-choice).
A fixed 16-page slot pool can hold only 32 requests. A floor per owner
strands capacity. Retain the simple shared allocation until measured
evidence justifies another policy. A wrapped ring would require another
proof against delayed readers. Bound each series before recycling.

Never recycle a crashed writer's partial claim individually. It may
have changed data without recording progress. Revoke the whole generation,
discard unsealed results, reap every child by its original process handle,
check remaining owners, then remove the mapping. Retry interrupted
cleanup without reissuing the same generation. Quarantine unknown owners.
A timeout or a PID cannot authorize reuse. PostgreSQL shared memory
needs a separate lifetime and abnormal-exit review.

Use explicit barriers outside measurements to stop a writer before,
during and after ownership and copy, and a reader before, during and
after comparison. Also stop both, lose a coordinator, delay a live
writer, reopen an old mapping, replay stale identities and interrupt
cleanup. Reject incomplete or wrong replies and superseded publications.
Require zero false successes, unexplained results, double releases or
residual mappings after confirmed cleanup. Limit fault children to
30 seconds and cleanup after a confirmed stop to 5 seconds. Compare
deterministic ledgers across Windows and ARM64, excluding timing.

### Bounded measurement

Freeze implementation before fresh seeds 1001 through 1005. Preserve
the [schedule](scheduled-shadow.md#native-checks), 2,048 ranges per cell,
normal 50 us gap with 1/4/16 producers and two consumers. Require 15/15,
all offered bytes without skips, p99 issue lag <=1 ms, completion within
5 ms after final deadline. Warm both, run two identical threaded A/A
controls per depth, then five alternating pairs, reference first on odd
seeds. Use scheduled p99 and achieved pages/s with the [paired rules](README.md#comparison-protocol)
and inclusive quartiles. No winner on unmatched work, a missed gate,
absolute A/A drift over 5% or an interval overlapping +/-5%.

At seed 1001 sweep all depths, 1/2/4 lanes and 200/50/10/2 us gaps,
reusing the paired 50 us observation for two lanes. Add skew, burst,
slow, stalled and periodic service at 16 producers and 50 us. Keep
reduced timestamp controls separate. Require explicit reconciliation
of all rejections. Compare CPU roles and logical shared bytes once.
Report process-private memory separately. No absolute host comparison.
Limit mapping metadata to 1 MiB, total private commit plus one mapping
to 512 MiB, each short invocation to 60 seconds, each remote short
job to 20 minutes and journals to 256 MiB per host.

Only after normal qualification attempt 5, 15 and 60 minute stages in
order. Use the same normal rate and two consumers at depth 16, continuous
absolute deadlines across windows, a separate per-stage wall limit of
duration plus 120 seconds and 256 MiB reports. Each stage requires all
short-run invariants, the same p99 and drain bounds per window, no
unreconciled work, saturation or accumulating pending work. Report mean
and worst windows. Reject growth above 16 MiB private commit from
the first complete minute to the last. Keep per-window counts by reader
and width, latency histograms, first/last identities and independent
input and output digests. Never substitute a short run for endurance.

### Source lifetime

Use pinned PostgreSQL 19.0 in a private, disposable network-disabled
container, one 8 KiB synthetic heap and the reviewed stock build.
Bound each container to two CPUs, 512 MiB and 900 seconds. Test a
separate EXCLUSIVE holder and a transaction-owned final decision.
Attempt mutation with outstanding work at release, cancellation, rollback,
termination, hard exit, maintenance and address reuse. Include forced
hint activity, a commit, a savepoint, recovery and an autovacuum challenge.
Inspect files only after stop. A single unguarded write or unproven
release order blocks 7d.5. Require a separate ADR even on success.

### Integrated offline control

At the frozen short result `238eb55`, test whether a separate process can
validate the **eligible prefixes** from both 7d.4 mappings and reject a
changed reference. Revalidate complete inputs, then take the first 2,048
ordered widths of each of the 40 audited 7c.3 members. Those widths have
no per-page identities. Assign synthetic ones and never infer their
original arrival times. Use four producers, two consumers and a 200 us
gap, per-generation limits as above, one pass. Repeat on ARM64. Compare
logical outcomes, excluding clocks. Account for all rejected pages.
Use unique synthetic reference tags per range and verify every byte.
Challenge both reply orders, missing or duplicate events, stale owner,
changed completer, changed address, retry, checksum failure, crash and
invalidation before sealing. Neither prior study contains live page bytes.

### Follow-up controls

At `238eb55` all five 16-producer normal cells missed the 1 ms issue
gate, including offers late throughout the schedule. Test the hypothesis
that spinning for most of each producer's 800 us interval competes with
its peers. Outside the reservation window only, sleep once until 300 us
before the original deadline when possible. Keep absolute deadlines and
every other rule. At depth 16 only, warm both, run two identical spinning
A/A controls then five alternating pairs (spinning first on odd seeds
1006 to 1010). Evaluate issue p99, CPU by role and unchanged normal
bounds with the same noise and paired rules. This is diagnostic only.
It cannot replace the registered series or authorize endurance.

Repeat the lifetime probe with synthetic peers suspended at the first
copy and first comparison throughout source loss. Park the two trials
independently, cap the combined database control at 25 seconds, confirm
both are still pending after the holder has gone, retire both and reject
the delayed replies. Limit fault process lifetimes to 30 seconds. This
tests a conservative rejection path under known loss. It cannot prove
ordering between PostgreSQL and an external observer.

## Reproduction

Use a private empty working directory for outputs under `runs/`, a clean
checkout and the shared machine lock. Keep timing serial and opt-in.
Use native 64-bit Windows for load, and the same release profile on
Apple ARM64 for independent checks. No external dependencies.

```sh
cargo build --locked --release --example page_queue
python -m lab.handoff
python -m lab.process_load runs/process.gz --capture
python -m lab.process_load runs/process.gz --decision
python -m lab.process_load runs/pacing.gz --pacing --capture
python -m lab.process_load runs/pacing.gz --pacing
```

For the remaining commands supply the trusted 7d.4 build archive,
the 7c.3 confirmation folder containing its reviewed matrix, the prior
capacity screen and the two 7d.4 stopped-cluster journals. Build the
example first. Use the [isolated procedure](scheduled-shadow.md) with
no concurrent timing. The probe takes its own lock. The private stock
archive SHA-256 was
`f1f0476af015a3a937a7afc3ae8acb7b82be660080d9cc2fa0f280635f1f4475`.

```sh
python -m lab.prefix_join HISTORY SCREEN SYNC WORKER
python -m lab.window_probe runs/lifetime BUILD lifetime
python -m lab.window_review runs/lifetime --lock lifetime
python -m lab.window_probe runs/overlap BUILD overlap
python -m lab.window_review runs/overlap --lock overlap
```

## Shared ownership

Two children map the same new local file. The supervisor owns the
children and a random nonzero epoch. The homogeneous 64-bit build uses
aligned atomic words throughout, including payload. The 4,723,712 bytes
comprise 4 MiB payload, 2,048 single-use 256-byte descriptors and 5,120
bytes for owner tickets, configuration, padding and counters. Independent
hot controls use 128-byte spacing. Packed adjacent owner words can share
cache lines. Occupancy and peak are shared contention points. There is
128 KiB source scratch per producer, bounded per-thread schedules and
logs, and no dynamic data in a descriptor. The copy path has no explicit
I/O, allocation or waits for a peer. Prepopulation cannot prevent OS
faults or descheduling. File-backed shared memory is a test transport.

Offer i owns ticket i+1. A writer probes at most 512 positions, unwinds
partial claims and records FULL on failure. A successful claim acquires
the prior release. One release store publishes the identity, page indices
and relaxed payload writes. A single lane acquires that publication,
checks owner, generation, ordinal, width and all words independently,
then releases each exact ticket and marks DONE. Lane order trades simple
ownership for head-of-line blocking. No observer can acquire a second
role of the same kind or seal twice. A seal requires both successful
exits at the supervisor, two completed roles, no reservations, every
descriptor DONE or FULL and an atomic transition from the open gate.
Admission also requires journal reconciliation and a valid source.
Cancellation races can still finish writing to the retired mapping.
All provisional matches are discarded.

Use the same ordering on x86-64 and ARM64. This assumes coherent local
OS mappings and native aligned 64-bit atomic operations across processes
on these targets. Neither Rust threads nor these trials establish a
portable interprocess ABI. Never truncate, replace, resize or mix builds
within a generation. Test one writer process with 1/4/16 threads and
one reader process with 1/2/4 threads. Do not extrapolate to separate
PostgreSQL workers per offer. PostgreSQL DSM would change attachment,
exit and recovery ownership. A crashed worker may never run a destructor.

### Fault result

At `238eb55` both native architectures completed the same 12 checks.
Worst observed cleanup was 131.541 ms on the Windows worker and
507.516 ms on ARM64. The controller repeated all checks at `9560910`
with a 156 ms maximum. These are separate bounds, with two simulated
permission errors per removal. Zero results admitted, zero orphan files
after confirmed cleanup. Transient orphan counts depend on progress.

- Death before reservation left zero claims. After reservation, in the
  middle of a page and before publication, five pages remained private.
  After publication a reader could already have released them.
- Reader death before, during or after comparison retained the first
  ticket. Killing both peers, suspending a live writer and killing the
  final seal process also prevented admission. The independent reaper
  remained alive. Simultaneous loss of the reaper is outside this proof.
- An altered last word failed byte comparison. A duplicate role,
  superseded epoch, creation over a previous file, reopening a retired
  generation and duplicate seal were refused. The harness challenges
  identity reuse logically. It does not force the OS to recycle a PID.
- Reopening for inspection and repeated retirement left the stopped
  ledger unchanged. The next fresh generation filled 512 pages under
  stall and another completed ordinary work. An unknown child or lasting
  unlink failure must leave the directory quarantined.

## Scheduled result

The frozen `238eb55` journal reconciled all 83 cells on the worker,
controller and ARM64. Every refused range had an exhausted scan.
Across mixed workloads 12,165 refusals cost 117,093 pages. Never use
this mixture as the normal loss rate. The threaded reference passed
15/15. Processes passed **10/15** despite matching 261,120 of 261,120
pages. The five 16-producer issue p99 values were 1.0037, 1.8537,
1.2792, 1.0766 and 1.6634 ms. Tails after the last deadline were all
below 0.87 ms. No 5, 15 or 60 minute stage qualified to start.

Five-run process medians at 20,000 ranges/s, except maxima. CPU ms
sum over threads by role and include spin and setup. Working sets can
overlap. The largest sum of the two role peak commit counters plus one
mapping was 9,978,880 bytes. This excludes the external test driver.

| Producers | Passed | Pages/s | Scheduled p50 / p95 / p99 us | Producer / reader CPU ms | Max slots / queued |
|---:|---:|---:|---|---|---|
| 1 | 5 | 170,034 | 17.6 / 33.2 / 46.7 | 109 / 219 | 34 / 1 |
| 4 | 5 | 169,997 | 19.2 / 36.5 / 45.5 | 438 / 219 | 27 / 3 |
| 16 | 0 | 169,850 | 266 / 1,572.6 / 2,104.1 | 1,500 / 219 | 425 / 47 |

| Producers | Reserve p50 / p95 / p99 us | Queue p50 / p95 / p99 us | Threaded p99 us | A/A p99 drift |
|---:|---|---|---:|---:|
| 1 | 0.2 / 1.1 / 1.5 | 0.1 / 0.1 / 0.2 | 53.3 | +2.65% |
| 4 | 0.2 / 1.1 / 1.5 | 0.1 / 0.1 / 0.3 | 52.0 | +78.86% |
| 16 | 0.2 / 1.4 / 2.3 | 106.1 / 1,438.3 / 1,947.6 | 974.5 | -6.07% |

Drift uses positive for a saving. All paired cost verdicts inconclusive.
At seed 1001, removing the intermediate timestamp changed scheduled p99
from 73.4 to 45.2, 52.8 to 61.6 and 1,514.2 to 1,403.5 us respectively.
Single controls cannot isolate instrumentation cost. At normal load
each of 16 producers matched 1,088 pages per cell and each width
matched 128 requests. Four ranges in the 15 runs completed after
producer stop. All reservations drained before sealing.

### Overload

Pages missed out of 17,408 per cell at seed 1001. Columns are consumer
counts. Zero misses do not establish timeliness.

| Producers | Offers/s | 1 | 2 | 4 |
|---:|---:|---:|---:|---:|
| 1/4/16 | 5,000 and 20,000 | 0 | 0 | 0 |
| 1 | 100,000 and 500,000 | 0 | 0 | 0 |
| 4 | 100,000 | 0 | 0 | 0 |
| 4 | 500,000 | 11,631 | 10,831 | 4,939 |
| 16 | 100,000 | 6,659 | 5,394 | 3,710 |
| 16 | 500,000 | 15,053 | 14,560 | 11,699 |

At the highest rate with 16 producers and two lanes, 72 one-page
requests and six 16-page requests succeeded out of 128 each. Service
ranged from 116 to 358 pages per producer. Slow and stopped service
missed 15,721 and 16,896 pages. Skew, periodic delays and bursts lost
none, but burst issue p99 reached 1.4183 ms. Pressure affects large
reads disproportionately. A faster refusal is never a speedup.

### Pacing diagnostic

At `8f9fb91` the sleep variant met the short bounds 5/5 times at depth
16, spinning 0/5. Median issue p99 was 0.301 ms with sleep and 1.339 ms
with spinning. Median producer CPU was 250 and 1,547 ms respectively,
reader CPU 219 and 188 ms. One spinning peer lost 894 pages and one
A/A control failed. A/A issue p99 moved from 0.8132 to 1.1189 ms.
**Inconclusive.** Only the arrival generator changed. Keep original
gates and test on fresh schedules before generalizing.

## Integrated result

At `f3b7839` both architectures reproduced identical logical ledgers
for 42 mappings, 82,070 ranges and 165,482 synthetic pages. No refusals.
7c.3 contributed 81,920 widths. The 7d.4 sync and worker paths supplied
74 and 76 prefixes covering 889 and 893 pages across controls. The
auditor verifies retries, owner and completer, locator, offset, checksum
flags and final result before generating the synthetic input. A partial
completion supplies only its verified prefix. No damaged page enters.
A short tag binds the synthetic pattern to the full retained identity.
It is never sufficient for admission on its own.

The reader checks every word against a separate formula. An intentionally
different reference tag failed on both paths. Both orders of terminal
and match messages agreed. Missing, duplicate, stale and altered records
failed in tests. Historical journals supply identity and width only.
The two delivery orders are replayed after the fact. No in-flight
PostgreSQL buffer lifetime is inferred.

## PostgreSQL result

Read pinned PostgreSQL 19.0 source. In `access/transam/xact.c` precommit
callbacks precede commit recording. Transaction end updates the process
array and processes invalidations before the lock release pass.
`utils/resowner/resowner.c` releases transaction locks via
`ProcReleaseLocks` in `storage/lmgr/proc.c`. Subcommit reassigns locks
to the parent. Subabort releases local claims. Relation cache invalidation
in `utils/cache/inval.c` cannot acknowledge observer quiescence. Normal
`storage/ipc/ipc.c` shutdown releases lightweight locks and calls exit
and DSM cleanup. A hard exit can bypass callbacks and cause postmaster
crash handling and recovery. No external process may infer safety from
a missing PID or late invalidation.

The heap visibility code in `access/heap/heapam_visibility.c` can set
tuple hint bits. Shared buffer hint paths and `MarkBufferDirtyHint`
in `storage/buffer/bufmgr.c` differ from ordinary dirty marking.
Writeback can persist earlier changes. A table lock permits plain reads.
The regular autovacuum path can skip locked tables. Its wraparound
handling has different constraints.

At `d024112` a terminated backend left an idle client waiting on test
input. Stopped the disposable fixture, excluded it and kept clients in
pending queries for termination. At `c238e6c` the autovacuum attempt
was unconfirmed. At `13be21d` forcing a statistics flush showed the
worker skipping the locked control and succeeding after release.
The first overlap capture had invalid line framing and failed review.
A fresh `9560910` run passed offline review.

- A plain page changed after reading under EXCLUSIVE and checkpoint.
  A frozen page did not. A hint-capable path is plausible. This test
  does not isolate a particular changed bit or prove continuous equality.
- EXCLUSIVE blocked seven attempts including UPDATE, tuple lock,
  maintenance, rewrite and DDL. A checkpoint completed. Rewriting and
  truncating changed locators. Refilling reused a block at the new one.
- Nine queued-writer trials progressed after release or after recovery
  and a fresh write. Sum 35,350 became 35,351. A provisional SQL decision
  survived commit, rollback to a savepoint created after lock acquisition
  with a subsequent decision, and released savepoint followed by commit.
  It disappeared on full rollback, rollback of the acquiring savepoint,
  cancellation, two terminations and a hard backend crash.
- In the acquiring-savepoint rollback the writer finished while the
  outer transaction was still open. After a hard crash PostgreSQL
  aborted the waiting writer and recovered the original sum. Two synthetic
  generations held through the challenges discarded five copying slots
  and 512 slots with 62 ready descriptors respectively. Delayed replies
  failed. The reaper knew about loss before resuming the children.

A separate holder with post-release notification has an unprotected
interval. The committed SQL row is a historical observation only. A
live seal must be owned by PostgreSQL while the protection still holds.
See [0023](../docs/decisions/0023-process-admission.md).
