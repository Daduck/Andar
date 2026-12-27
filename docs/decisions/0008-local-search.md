# 0008 · Bounded search on one physical computer

**Accepted for E4 and 4c.** Extend the [local journal](0005-local-journal.md)
and [policy controls](0006-policy-controls.md) within the existing
[trust boundary](0004-experiment-workers.md). The [E3 pilot](0007-private-pull.md)
subsequently [passed on two computers](../../experiments/physical-pilot.md).
Its queue remains independent of this decision.

## Why one coordinator

The [4a diagnosis](../../experiments/order-results.md) found material
observation overhead and sensitivity to lookup order. The
[4b controls](../../experiments/policy-results.md) found that protecting A
can be very expensive when B revisits pages. More machines can increase
coverage. Neither result suggests that competing measurements on the same
hardware would be reliable.

Use one private local queue per search. A foreground Python process uses the
existing SQLite connection, root lock, pinned Rust binary, child watchdog,
pair verifier and statistical rules. A separate append-only table keeps
the conditional schedule out of the frozen v1/v2 job and remote receipt
schemas. Dispatch records precede execution. Replay accepted evidence in
journal order to reconstruct the next job, including selection, extensions,
stagnation and freeze. A lost attempt spends its reservation. Idle time
outside an allowed window consumes no measurement allowance.

For this setup, Windows and WSL acquire the same per-user Windows byte-range
lock through a short-lived Windows Python helper. Its pipe closes on parent
exit. Native Linux uses a per-user file lock. A second lab worker cannot
time a trial while a guarded build or search holds the slot. Separate users,
external programs and bare Cargo invocations require operator coordination.
There is no daemon, shared writable network filesystem or public dispatch.

## What can change

Search only the twelve named settings in the [protocol](../../experiments/local-search.md).
The policy enum, bitmap and two resident lists require no extra allocation.
A window candidate asks when to bypass a dense run. A probation candidate
asks how much of the arena to reserve for proven reuse. Keep an unmodified
family control for both. The fixed sweep is transparent. The adaptive arm
tests whether local improvement is more useful than predetermined coverage.
Separate equal allowances avoid giving the second arm free points through
memoization. Share the expensive downstream test only when the two choices
coincide. A scalar score only orders simulation follow-ups. Preserve every
component and do not trade a failed guardrail for a favorable mean.

Measure a separate LRU publication variant. A leader with zero followers
clears the key without constructing a shared result or replacing the
page-sized flight. Recheck under the original mutex and leave the full
waiter path, failure handling and notifications intact. Keep every flight
buffer budgeted. Immutable shared handles would need bounded ownership after
eviction. Sharding changes both contention and victim choice. Defer both
until a simpler change and separate probes justify additional state.

## Consequences

The [operating guide](../../experiments/campaigns.md#scheduled-local-search)
describes the limits and restart behavior. This is a trusted local evaluator.
The search cannot accept executable text, download candidates or authorize
promotion. A terminal result can recommend review, report uncertainty or
reject all candidates. Keeping the original controls selectable makes
rollback a new pinned run with the previous reference. No setting is
written back to the reader. A public progress mirror would require a
separate export review.

The [first series](../../experiments/local-results.md) supports keeping
the current defaults. Q2 loses B reuse at 32 MiB. Lower diagnostic lock
totals did not establish the paired engine target. Retain the short path
only for controlled reproduction.
