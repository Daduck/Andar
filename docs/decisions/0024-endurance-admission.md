# 0024 - Keep live comparison closed after the continuous queue filled

Accepted after [7d.7](../../experiments/transaction-seal.md). Extend
[0023](0023-process-admission.md). **No go for 7d.5.** PostgreSQL remains
responsible for every query, page read, write and recovery decision.
Keep the pilot guest off. Do not copy live pages or serve reads.

| Requirement | Finding | Decision |
|---|---|---|
| Ownership and reuse | A parked reader prevented wrap on both architectures. Existing crash tests require a trusted supervisor | Accept [offline reuse](../../experiments/transaction-seal.md#reuse-result) only |
| Arrival qualification | [15/15](../../experiments/transaction-seal.md#fresh-result) including 16 producers | Eligible for endurance. No speed claim |
| Sustained coverage | [5 and 15 minutes passed](../../experiments/transaction-seal.md#endurance-result). The hour trial reached 512 slots and refused 468 pages | Failed even with acceptable issue p99 and final tail |
| Reproduction | Two independent replays matched the timing worker, including drain and rejected work | One timing host. No cross-host timing inference |
| Source protection | [A restricted login](../../experiments/transaction-seal.md#source-result) prevented the owner shortcut. ACCESS EXCLUSIVE also stopped ordinary readers | Metadata only. The owner remains trusted |
| Verified prefix and final result | The fixture accepts simulated verification and terminal outcomes | Require actual database-owned evidence across the same protected interval |
| Isolation, deactivation and cost | No instrumented byte build, off switch or live peer-loss trial | Preserve all [original pilot gates](../7d6-plan.md#7d5---conditional-live-pilot) |

## Alternatives and next evidence

Increasing the pool could absorb a short burst. It changes the resource
budget and cannot establish why the queue filled. Silently pacing catch-up
by shifting deadlines hides missed arrivals. Retrying the hour until a pass
would select a favorable run. Keep each result and every original cutoff.

Prioritize a separate offline experiment at 4 MiB. Compare a controlled
producer pause with a reader pause and an unchanged reference. Bound
the event history around the first high-water crossing and measure
instrumentation overhead. Preserve absolute deadlines and record actual
order, refusals and lane backlog. Freeze a new study before testing a
remedy. Require fresh short qualification and all three sustained stages.

Independently require a trustworthy binding between the verified prefix,
source lifetime and terminal outcome. Challenge mutation, rollback and
peer death without live page transfer. A new affirmative decision covering
every prerequisite is still required before the isolated pilot.
