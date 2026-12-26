# 0009 · Measure repeatability and charge nonresident history

**Accepted for the E5 and 4d experiment.** Continue the
[one-host journal](0008-local-search.md). Keep the original file reader,
flight table, publication path, default policy and released trace IDs.
See the [preregistration](../../experiments/reuse-study.md) for thresholds.

## Why this experiment

The [previous series](../../experiments/local-results.md) exposed two
separate problems. A shorter critical section did not establish a joint
rate and latency gain under load. A static probation target protected A
but lost all 30,720 B hits on repeat at 32 MiB. More trials of the same
split would leave both explanations open.

### Duration

Use a fresh process for each member. Pool complete, independently warmed
epochs within it. A single longer scan would change the working set.
Replaying into a retained cache would turn a cold scan into a reuse test.
Each epoch therefore starts with an empty reader. Sum work, elapsed time,
CPU and bytes. Pool measured request latencies and take the slowest
individual scan. A pair still contributes exactly one observation. Keep
the OS cache uncontrolled and verify the source before each pair. A
separate settling experiment can reveal sensitivity to that choice.

Protocol 2 varies duration on the baseline. Protocol 3 repeats the
duration test on the pinned study binary before timing any candidate.
A longer member spends time that could buy more independent pairs.
Choose duration using the predefined A/A rule alone. Keep high-noise
cells visible and unresolved even when a median looks useful.

### Storage

Retain a fixed direct-mapped table of full keys with a queue indicator.
A tag carries no page data. A collision can erase a hint. It cannot
create a resident hit. Charge every tag to the same byte cap as the
original arena, buckets, fixed buffers and reader state. Record actual
slots for each policy. Process RSS also includes trace and measurement
storage and is a separate limit.

- Ghost promotes a page on return after eviction. Its parameter sets
  a probation target in sixteenths of usable slots.
- Feedback starts at 2/16. On a return it adjusts the target by a bounded
  step toward the queue that lost the page, between zero and capacity
  minus one. The adjustment affects subsequent victim choices.
- Second remembers bypassed misses and admits a second observation to
  ordinary LRU. A nonzero interval forces admission on every Nth miss.
  The counter includes misses admitted from history.

These are deliberately small hypotheses. Exact unbounded ghost queues,
per-database hints and a second ingestion path would each introduce a
different cost or information advantage. All settings use the existing
mutex and pins. Preserve full-key equality, duplicate-fill rejection and
coalescing. A file preflight checks complete answers. Serial measured
read counts must also agree with the corresponding immediate-fill model.
Parallel fills can arrive in a different order.

### Allocation and trust

Protocol 3 uses three independent search arms. Charge both deterministic
executions of each screen. An extension adds only the unseen cells.
Rotation balances arm positions. The planner uses development data only.
Shared control cost and downstream file cost stay outside the arm race.
Reconstruct proposals and freeze points by replaying the append-only
journal. Keep completion, scientific eligibility and promotion separate.
A new setting needs a reviewed code change and a new pinned study.

The read-only monitor exports aggregate measurements and public policy
names. Mask reserved checks by ordinal. Keep the evaluator, raw inputs,
seeds, source hashes and host identity private. Windows and WSL on one
computer can test recovery and sensitivity. Independent hardware remains
an [E3 prerequisite](0007-private-pull.md).

The [first long study](../../experiments/reuse-results.md) recovered
repeat hits and missed the mixed byte target. It leaves every candidate
experimental. The [ARM64 replay](../../experiments/reuse-screening.md#independent-arm64-replay)
confirms why cross-platform checks must retain actual allocation sizes.
