# 0023 - Retire failed generations and defer live page comparison

Accepted after [7d.6](../../experiments/process-shadow.md). **No go for
7d.5.** Extend [0022](0022-scheduled-admission.md). Keep PostgreSQL in
control of SQL, reads, writes, transaction visibility, WAL and recovery.
No live bytes or pilot guest. No read substitution or migration.

| Prerequisite | Evidence | Verdict |
|---|---|---|
| Shared ownership | [Two native architectures](../../experiments/process-shadow.md#shared-ownership), one process per role | Pass offline only |
| Reclamation and bounds | [12 faults](../../experiments/process-shadow.md#fault-result), 4 MiB payload and 0.505 MiB metadata | Pass with a surviving trusted supervisor. Unknown owners require quarantine |
| Source protection | [Queued writer](../../experiments/process-shadow.md#postgresql-result) progressed during an open outer transaction. A plain read changed bytes | Blocked. Require continuous protection even across savepoints, hints and crash |
| Copy point and terminal identity | [Prior metadata](../../experiments/scheduled-shadow.md#verification-window) and [offline prefixes](../../experiments/process-shadow.md#integrated-result) agreed | No proof across a live copy |
| Coverage and stability | [10/15](../../experiments/process-shadow.md#scheduled-result), failed p99 at 16 producers | Blocked. Endurance ineligible |
| Reproduction | ARM64 independently reconciled the Windows journal and recreated all 42 logical ledgers | Pass for recorded work. No portable timing conclusion |
| Cost and deactivation | Existing stock and disabled metadata control, [fixed SQL protocol](../../experiments/forward-confirmation.md#sql-decision) | No disabled byte build, live peer failure evidence or SQL copy cost |

## Design consequences

Retire the whole generation on uncertain ownership. Individual reclaim
would need proof that no late writer or reader can touch any claimed
page. Single-use descriptors avoid a wraparound proof. They do not
provide continuous reuse. A fixed slot ring strands space on small
reads. A variable ring can stall behind its oldest reader. Producer
partitions isolate pressure but strand capacity under skew. Prior
[allocation results](../../experiments/scheduled-shadow.md#frozen-choice)
do not support those changes. Avoid introducing a DSM allocator or
extension before a database-owned source contract exists.

A provisional match can race retirement. Only a final, single-use seal
can admit a complete batch. A stale PID, token, message order, reset
flag, snapshot or heartbeat cannot prove ownership. The experiment
trusts the reaper and never remaps a failed arena for new work. A lost
reaper, file replacement, machine failure and arbitrary untrusted
writers are outside this model.

## Reopening work

1. Investigate a transaction-owned final decision under a top-level
   lock on a sealed synthetic source. Include subtransactions, ordinary
   reads capable of hint updates, backend loss and changed incarnations.
   Reject all unknown results. A separately delivered lock-loss message
   can arrive after mutation.
2. Preregister a fresh load with a calibrated arrival driver. Separate
   scheduling error from reservation and reader delay. The [pacing
   signal](../../experiments/process-shadow.md#pacing-diagnostic) is a
   hypothesis. Require all depths and the original thresholds. Require
   safe bounded reuse before continuous 5/15/60 minute stages.
3. Reassess the verified prefix point, final outcome, complete off
   switch, fail-closed peer loss, original SQL checks and resource
   limits in a new decision. Only a new affirmative decision may
   open the [conditional pilot](../7d6-plan.md#7d5---conditional-live-pilot).
