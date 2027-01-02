# 0025 - Keep reader assistance in the finite harness

Accepted after [7d.8b](../../experiments/reader-help.md#confirmation-result).
Extend [0024](0024-endurance-admission.md). The storage path stays
unchanged. No continuous port, pilot guest, live page capture or read
service. PostgreSQL still owns reads, writes and recovery.

## Decision

A second reader may claim an untouched synthetic range in the finite
example. The [ownership rules](../../experiments/reader-help.md#ownership-and-interruption)
require a single successful claimant, validation of all bytes, exact
ticket return and one acknowledgement. Uncertain progress invalidates
the generation. Retain the prior legacy reader and its original
continuous wrap checks. Never infer that a stalled owner is dead.
Finite claim tags must not be reused across laps.

The paired confirmation removed 8,569 missed pages during single-reader
pauses while retaining normal coverage. With simultaneous producer
release the assisted reader missed 7,745 of 435,200 pages versus 6,158.
The direction is noisy. The loss is real. Both burst improvement and
capacity failed the frozen gates. Independent replay reproduced the
decision. The earlier failed hour still has no event-level explanation.

## Alternatives

- Private heads keep contention low but cannot cover a parked peer.
- Earliest-ready, local-first and rotation all covered one parked
  reader in development. Rotation had the fewest simultaneous misses
  on the primary screen. That choice did not survive qualification.
- Waiting for evidence of backlog removed most failed claim operations
  but hurt recovery in development. The precheck and alternate
  verification loop also missed more pages. Keep these controls
  confined to the experiment.
- No readiness bitmap yet. A high scan count alone cannot show whether
  notification cost or lack of reader execution limits burst service.
  More storage, hidden pacing or discarding difficult inputs would
  change the question.

## Evidence needed next

Measure runnable delay, CPU service, publishing, outstanding tickets
and returns around the first refusal on the same timeline. Compare
the observer with an unobserved control before interpreting it.
Keep 4 MiB, two readers, full verification and absolute deadlines.
Require a material remedy, fresh preregistered inputs, collision and
retirement proofs, 15/15 short cells and sequential 5/15/60 minute
passes. The independent database protection and live admission
requirements from 0024 still apply. A size or rate change needs its
own decision.
