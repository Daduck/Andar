# 0010 · Replicate frozen candidates on native workers

**Accepted for the experiment.** See the [pilot](../private-pool.md),
[protocol](../../experiments/physical-study.md) and
[run instructions](../../experiments/physical-run.md).

## Scope

The [local search](0008-local-search.md) owns selection and the
original precision ladder. The [private queue](0007-private-pull.md)
owns independent, bounded replications. Preserve both journals. Freeze
the candidate, seeds, conditions, control rule and duration choices
before dispatch. Sending an adaptive search to another host would also
move its feedback state and change the order in which it learns.

Each v3 file receipt owns one snapshot, all depths and all comparisons
for its workload. The queue holds later stages until it has accepted
every receipt from the preceding stage. This costs idle time on faster
workers. It keeps the holdout independent and makes the matched
throughput experiment auditable. A local pause survives dispatcher
restarts. An incomplete campaign stops progression. The separate E3
pilot tests recovery with a new lease generation.

## Portability

Use the same source, lockfile, evaluator and input hashes. Pin native
binaries locally. Require the exact effective capacity and incremental
policy costs. Keep a platform-specific allocation offset common to
all cached policies, retain the actual totals and check the cap.
A cache with fewer slots changes the experiment. Falsely assigning the
same metadata size to each platform would hide that risk.

On Darwin use the native 64-bit getrusage layout in the benchmark and a
live proc_pidinfo sample from the parent. See Apple's
[resource](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/resource.h)
and [process](https://github.com/apple-oss-distributions/xnu/blob/main/bsd/sys/proc_info.h)
headers. The child probe and high-water check have different purposes.
Reject a missing live reading while the child is running and a missing
native peak on a scored v3 member. Sampling cannot impose a hard OS
limit. There is no new runtime package or native dependency in the engine.

## Trust and review

The worker can create a high-entropy secret locally. Operators exchange
the request digest and server certificate fingerprint via a trusted
channel. Verify the fingerprint before sending credentials and require
standard certificate and IP checks for the exchange. Retain the original
invitation route for private file delivery. Neither route allows shell
commands, public inbound access on a worker or unattended code updates.

Reconstruct the request, member bindings, serial answers, local control
and signed effects at the coordinator. Retain the receipt size to permit
offline reconstruction of its digest. Use independent noise bands for
each panel. Show disagreement, uncertainty and consistent gains below
the target. Require the original guardrails for qualification. Do not
combine levels across hosts or let a score authorize any action.
Rollback consists of draining workers and stopping the optional services.
Standalone E1 and the original engine remain independent.

## Evidence and recovery

The [physical pilot](../../experiments/physical-pilot.md) verified
reassignment. The [fixed study](../../experiments/physical-results.md)
used zero lease retries to preserve independent inputs. A lost final
task remains incomplete even after late delivery. Replaying a different
input in a separate pool preserves both histories. Keep the surviving
estimate, avoid merging the two bands and retain existing defaults.
The [completed supplement](../../experiments/physical-results.md#delivery-exclusions-and-budget)
confirmed the subthreshold byte gain on both hosts. The original audit
continues to reject the missing receipt.

A lengthy live read interfered with coordinator writes. Take an online
SQLite backup for receipt replay and run the expensive checks against
the copy. Continue validating the read-only export on refresh and skip
replacing the file when its bytes are unchanged.
