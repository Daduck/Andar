# 7d.7 - Arrival qualification and transaction-owned decisions

## Registration

Start at `a05bce3` after [0023](../docs/decisions/0023-process-admission.md).
The [earlier diagnostic](process-shadow.md#pacing-diagnostic) does not
qualify the new driver. No live page transfer, read substitution, pilot
guest or production database. Use the same three approved roles and
preserve activity checks, private evidence and the existing dashboard.

### Fresh arrivals

Test whether one sleep ending 300 us before each deadline when possible
can meet the [original normal bounds](process-shadow.md#bounded-measurement).
Keep absolute deadlines, 4 MiB payload, two processes, two reader lanes,
20,000 ranges/s, 2,048 offers per cell, 1/4/16 producers. At each depth
warm both variants, run two identical spinning controls (seed 900), then
five alternating pairs against spinning IPC, reference first on odd
seeds 1101 through 1105. No tuning after capture. The old width formula
repeats every 16 seeds. Use Gray order for the 16 groups in each 256
offer block and rotate by the block number for the new seeds only.
Check independence against all prior orders and balance by producer
and width. Every cell must still offer 17,408 pages.

The paced candidate must pass all 15 cells, with no losses, issue p99
at most 1 ms and all work complete within 5 ms after the last scheduled
arrival. Separate reserve and reader delay from issue. Keep reference
failures. Only compare matched work under the original A/A and paired
rules, using achieved rate and scheduled p99. Qualification is distinct
from a speed claim. Keep the 60 second child, 20 minute job, 256 MiB
journal and 512 MiB commit limits. Replay independently on the controller
and ARM64. Do not compare raw timing across machines.

### Source control

Test a one-page, frozen, synthetic heap on the pinned stock PostgreSQL
19.0 build from [7d.6](process-shadow.md#reproduction). Use the same
network-disabled disposable container, two CPUs, 512 MiB and 900 seconds.
Compare a queued reader and writer under ACCESS EXCLUSIVE with the
prior EXCLUSIVE observations. Move the final metadata decision inside
the transaction. Bind an issued identity to a specific transaction,
backend, relation, physical locator, boot and publication. Require a
complete verified prefix and a matching terminal outcome. Only a
committed receipt can survive. Test lock loss, aborted and committed
subtransactions, stale replay, changed sources, malformed results,
cancellation, hard exit, recovery and duplicates. Include an
owner-side mutation challenge. Any unguarded mutation, ambiguous
reply or stale admission blocks live use. Test SQL metadata only.

### Reuse and endurance

Require normal qualification and separately tested bounded continuous
reuse before starting a five-minute stage. Advance through 15 and 60
minutes only on success. Keep the [registered endurance limits](process-shadow.md#bounded-measurement)
including continuous deadlines, per-window checks and memory growth.
Stop on the first failure. Never restart a failed stage to replace its
result. A short proof of wrapping cannot qualify endurance.
Publish a new decision with remaining prerequisites and update the
[roadmap](../PLAN.md), [backlog](../BACKLOG.md) and permanent dashboard.

## Continuous protocol frozen after short qualification

At `06f32a7` the paced candidate passed 15/15. Test sustained service
in the same two processes. Reuse 2,048 descriptors in ordinal order.
Bind every state transition to the exact lap. A refused offer also
requires acknowledgement. If the preceding occupant has not finished,
abort without overwriting it. Retire on unknown state or death.
Use one two-second wrap check and one stopped-reader collision per
architecture before the first timed stage. Exercise the same byte
oracle and ordinal ticket on every lap. The checks are correctness
controls only.

Use 16 producers, two consumers, 50 us gaps and seed 1105 with no
deadline resets, including across one-second reporting windows.
Record each role's first and last ordinal, counts, width and producer
totals, identity checksum, delay bins and worst finish, then reconcile
both sides with an independently regenerated schedule. Keep the two
consumers' completion work separate. An exact boundary after 1 ms
allows at most 200 late starts per 20,000 offers. The last completion
per window must be within 5 ms after its last scheduled offer.
Require zero losses, no saturation, no skipped or duplicated work and
no outstanding leases at seal. Account for work still pending at each
window boundary. Keep the [memory limits](process-shadow.md#bounded-measurement)
and sample private commit during execution. Include all preallocated
aggregate storage in the budget. Stop on failure with at most one
additional full drain window under normal scheduling. Preserve the
failed window and exclude later drain work from qualification.
On success review the entire journal before launching another stage.
Use native Windows for timing. Keep the Mac for independent replay.
Do not reset deadlines, drop failed windows or mix the fixture with
SQL. A qualified synthetic window grants no authority to copy live data.

## Owner boundary amendment

The first stock run at `4908dfa` admitted a provisional owner result
despite a rolled-back tuple lock that changed the stopped page. It did
not commit that result. Keep this negative observation. Under the same
source budget repeat with a separate dedicated login required at both
entry points. Check the original session identity even inside a definer
function. Refuse an owner acting through a role switch. The privileged
owner remains a trusted administrator and is outside the proposed
application boundary. Remove unconsumed requests on transaction end
and verify zero retained requests. Test refusal on a stale transaction
before checking a bad locator in the offline reviewer. Neither control
can police a superuser or replace a byte oracle.
