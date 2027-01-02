# 7d.6 execution plan and conditional 7d.5 pilot

The objective is a safe page comparison between AndarDB and PostgreSQL.
Complete 7d.6 first. The number 7d.5 names the previously deferred live
pilot. Only a new affirmative decision can open it. PostgreSQL retains
authority over every read, SQL answer, write, transaction, WAL record and
recovery operation. Serving pages belongs to a later 7e decision.

**Outcome** · [The completed review](../experiments/process-shadow.md)
rejected normal timing at depth 16. The endurance branch did not open.
[Decision 0023](decisions/0023-process-admission.md) keeps 7d.5 closed.
Remaining prerequisites are in the [backlog](../BACKLOG.md).

## Starting evidence and operating rules

Read [AGENTS](../AGENTS.md), the [roadmap](../PLAN.md), [backlog](../BACKLOG.md)
and decisions [0016](decisions/0016-range-observer.md),
[0018](decisions/0018-immutable-segments.md), [0020](decisions/0020-shadow-admission.md),
[0021](decisions/0021-live-shadow-review.md) and [0022](decisions/0022-scheduled-admission.md).
Check the branch, source identities, available resources and previous
evidence. Preserve every negative, interrupted and inconclusive result.

At baseline `69a66b1` the [7d.4 scheduled load](../experiments/scheduled-shadow.md#normal-coverage)
covered 261,120 synthetic pages at 20,000 ranges/s in 15 runs. The shared
4 MiB pool missed 819 and 8,584 pages at 100,000 and 500,000 ranges/s
respectively with 16 producers. The atomic precheck had no qualified
speed advantage. All 222 worker pages completed in another process.
SHARE admitted a row lock that changed a frozen page. EXCLUSIVE survived
five challenges. Its lifetime and protection against all changes remain open.

Before each measurement register the hypothesis, reference, workload,
limits, pass conditions and stop rules. Apply the [comparison protocol](../experiments/README.md#comparison-protocol).
Freeze candidates before fresh holdouts. Distinguish model, offline
bytes, database metadata, live bytes and authoritative service. Never
compare raw timings across machines or different completed work.

## 7d.6a - Process-shared ownership

Implement a minimal synthetic handoff outside PostgreSQL callbacks.
Compare a shared preallocated pool, per-producer queues, one writer per
buffer, fixed and variable ring reservations, generation-based reuse and
PostgreSQL shared memory where applicable. Implement only alternatives
with concrete hypotheses. Document layout, alignment, memory ordering,
cache-line contention, false sharing, publication, safe reuse and x86-64
and ARM64 behavior. Use process-independent offsets and identities.
Never store private pointers in shared structures. Keep candidate payload
at or below 4 MiB. Budget metadata, scratch and process overhead separately.
No peer wait, allocation, file or network I/O in the copy path.

## 7d.6b - Failure and cleanup

Force real process exits before reservation, after reservation, mid-copy,
after copy before publication and after publication. Kill the consumer
before and during comparison and after comparison before release. Exercise
simultaneous deaths, coordinator restart, a delayed live process, reused
process identities, stale messages, reopened mappings, repeated cleanup
failures and capacity exhaustion. Compare individual reclamation with
retiring the generation. A timeout cannot establish death or authorize
reuse. Unknown ownership must fail closed.

Require zero false matches, partial or stale admissions, duplicate frees,
unrecorded losses, observed deadlocks or permanent reservations after
confirmed cleanup. Bound cleanup time and memory. Explain every rejection.
Observation cleanup confers no database recovery capability.

## 7d.6c - Source lifetime

Inspect the pinned PostgreSQL 19.0 lock, transaction, resource-owner,
backend cleanup, shared memory, invalidation, hint and dirty-buffer paths.
Test a frozen synthetic table under EXCLUSIVE. Specify the order of the
last valid seal, epoch invalidation, lock release and subsequent mutation.
Try database-owned lifetime enforcement and alternatives to a separate
holder. Test normal and unexpected release, including these cases.

- Commit, rollback, savepoints and subtransaction rollback.
- Cancellation, normal termination, unexpected backend death, holder loss
  during copy and during comparison, restart and recovery.
- Concurrent writes, SELECT FOR UPDATE, VACUUM, VACUUM FULL, autovacuum,
  checkpoints, forced hints, rewrite, truncate, address reuse and DDL.

Challenge vulnerable intervals with pending replies. Reject the entire
affected comparison on unknown state. Snapshot equality cannot certify
an intervening interval. Keep live page transfer disabled.

## 7d.6d - Integrated offline replay

Combine the process queue, publication epoch, verified prefixes and final
outcomes. Reuse qualified 7c.3 and 7d.4 evidence where its fields permit.
Exercise multiple processes, owner/completer changes, short reads and
retries, delays, reordering, duplicates, checksum failures, crashes,
lock loss, address reuse and restarts. Compare each eligible page against
an independently established byte oracle. Inject incorrect references
and stale responses. Repeat relevant prior controls.

## 7d.6e - Cost and stability

Compare the new solution with the threaded 4 MiB 7d.4 reference. Use
fixed arrivals, 1/4/16 producers, 1/2/4 consumers and 5,000, 20,000,
100,000 and 500,000 offers/s. Include small and large reads, steady
traffic, skew, bursts, slow and stopped consumers and repeated restarts.
Report overload separately. Keep the two-consumer normal gate at 20,000/s
with full coverage at every depth, p99 issue lag at most 1 ms, all
accepted work done within 5 ms after the final scheduled arrival and
all correctness invariants intact.

Register separate endurance budgets before testing. Start short and
advance conditionally through 5, 15 and 60 minutes only after preceding
checks pass. Bound journals with independently reconcilable aggregates.
Check averages, worst windows, memory growth, accumulating backlog,
starvation, capacity loss and degradation. Measure offered and matched
pages, rejection reasons, coverage by reader and width, queue depth and
delay, reservation time, throughput, p50/p95/p99, CPU by role, shared
and private memory without double counting, cleanup time and instrumentation
cost. Use A/A controls, alternating pairs and independent holdouts.

## 7d.6f - Decision

Critically review races, assumptions and test coverage. Write a new ADR
with explicit evidence and a verdict for each prerequisite.

- Shared ownership, fault containment, bounded cleanup and memory.
- Enforced source protection, safe lock-loss invalidation and verified
  copy point with terminal checks.
- Full normal coverage, accepted stability tests and independent
  reproduction on relevant architectures.
- Separate instrumented build, complete off switch, a fixed SQL and
  resource protocol and isolated peer-failure evidence.

Keep every gate intact. On a negative decision, record specific reasons,
continue safe offline improvements within scope and leave the live pilot
closed. On an affirmative decision, proceed automatically.

## 7d.5 - Conditional live pilot

Use only the dedicated disposable Ubuntu Docker guest on the reserved
worker. Preserve stock and a separately disabled build. Start with one
synthetic table, one 8 KiB page, one reader, one protected publication
and one independent verified AndarDB reference. Copy the actual verified
page at the approved point and compare every byte. Expand only after
success to more pages, queries, sync and worker paths, concurrency and
larger synthetic fixtures. Separate disabled, enabled, peer loss, full
queue, late replies, restart, source loss and deliberately wrong reference
checks. Detect a wrong reference without changing PostgreSQL answers.

Keep faults outside timing. Use [schedule B](../experiments/quiet-window.md#validation)
with two seconds of quiet and all [eight original SQL checks](../experiments/forward-confirmation.md#sql-decision)
under their original conditions. Require stock drift at most 5%, median
saving at least -5%, Q1 at least -10%, identical SQL answers and page
profiles, zero false matches and no hidden losses. Stop on unknown
mutation, an unqualified copy, unexpected database effects or a budget
breach. Shut down the guest after use.

## Three hosts, reporting and delivery

The controller owns Rust, architecture, source review, isolated
correctness checks, independent verification, Git and the permanent
dashboard. The Windows worker owns native load, process faults and
endurance. The ARM64 Mac independently checks ordering, alternatives,
faults, journals and suitable endurance cases. Parallelize independent
work. Follow RemoteCompute and household priority, monitor active jobs
and avoid interference with measurements. Continue eligible work if a
host is unavailable. Keep credentials, machine identities and journals
private. Use only existing resources and no added paid services.

Extend the [permanent dashboard](progress-website.md) with phase pages,
overall progress, next decision, machines, tasks, waiting and credible
remaining-time estimates. Show shared memory and buffer use, active and
released leases, crash cleanup, rejections and stale generations, coverage,
CPU, throughput, latency, stability over time, comparable history, positive,
negative and inconclusive evidence and a visual live checklist. Distinguish
offline verification, PostgreSQL metadata, live comparison, service and
full migration. Preserve the public introduction and owner-only Access.
Do not create a separate dashboard.

Use Rust first, minimal C or unsafe code with documented invariants,
synthetic fixtures and English public artifacts. Keep dependencies minimal.
Update README, plan, backlog, ADRs, protocols and runbooks. Test locally,
review staged changes, commit in small steps and sync the working branch.
Proceed autonomously between qualified stages. Resolve technical issues,
retain failed trials and request help only for genuine blockers, required
safety decisions or physical intervention. Finish with verified outcomes,
remaining risks and a recommendation.
