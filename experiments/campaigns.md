# Campaign protocol

A campaign runs several competing solutions under the same rules and
keeps the full history. The [standalone CLI](../README.md#run-the-experiment) also runs individual
workloads. The [private worker pilot](../docs/private-pool.md) supports
independent hosts. Scheduled rounds and search are future work.

## Run locally

From a clean checkout on Windows or Linux with Python 3.10+ and Rust, run
the following commands at the repository root. Use Python 3 for `python`.

```sh
cargo build --release --locked -p andar-bench
python -m lab init experiments/local.json
python -m lab run first
python -m lab status first
```

Use a second terminal for `python -m lab pause first` (drain the current job)
or `python -m lab cancel first` (stop permanently). Ctrl+C interrupts the
foreground attempt. Use `python -m lab resume first` after a pause or crash.
Keep the original checkout and binary. To repeat from scratch, copy
[the definition](local.json) under runs/ and change its campaign alias.
Use a fresh alias for every new series. Use only non-identifying public aliases.

The journal in `runs/lab/history.sqlite` and per-attempt directories are
private. Only one worker owns the local root at a time. Use one root per
physical machine. The worker refuses a different build or host. The initial
workload digests cover every trace and oracle in generator order. The worker
records a unique attempt and binds it to the plan before invoking the CLI.
Only a successful replay can supply the two comparisons per case.
The standalone HTML and CSV retain their exploratory reference selection.

Limits cover benchmark attempts including verification and retries, excluding
one-time setup and compilation. A trial is one attempt. CPU budget charges
wall time for all reserved lanes including a helper, a conservative upper
estimate for the serial CLI. On loss of the worker the benchmark exits when its pipe closes.
Recovery charges the full outstanding reservation. Memory is peak benchmark RSS sampled every 50 ms. Disk covers
retained campaign artifacts, with 64 MiB free required per simulation.
The initial small file pair reserves at least 600 MiB. Keep the [paired
protocol](README.md#mixed-order-study) separate from deterministic simulation.
These are admission and watchdog limits for trusted workloads. Short peaks
can escape sampling. Keep the queue on local storage with space for its
journal. Never run untrusted code under this monitor.

## Example campaign

Ask whether a scan detector can protect A when requests arrive out of order.
First exercise the runner with the existing small mixed simulation, seed 42,
LRU as a fixed reference and both CLOCK and the current detector as candidates.
A single replay already produces all three results. Extract the comparisons
from that run once. Queue further seeds as separate jobs. Repeating an
identical deterministic replay checks reproducibility. It adds no independent
evidence about timing or other inputs.

After 4a, alternate reference and candidate file trials on one machine.
A second computer can explore other approved detector windows or repeat a
promising result using its own local reference. Keep an unmodified detector
as a control. Change one parameter per comparison before exploring interactions.

An example stopping rule is two hours of aggregate worker time or 30 candidate
evaluations, whichever comes first. Reserve part of the allowance for repeats.
Count builds, failures and retries against the time budget. These values are
illustrative. Require explicit limits in each campaign.

## Private pool pilot

The [operating guide](../docs/private-pool.md) covers reviewed definitions,
hardware groups, HTTPS and the two-host acceptance checklist. A lease is
one complete local campaign with one immutable alias. The coordinator
reconstructs its E1 requests and validates the whole receipt before
committing scores. Distinct aliases preserve independent repetitions.
Use [v2 controls](policy-study.md) for the expanded buffered policy set.

## Leaving the lab running after E3 and E4

The operator chooses allowed work, available hours, machine limits and an
overall allowance for a series of rounds. Start a worker once and let it
pull jobs during those hours. A local worker can explore parameter choices
overnight. With two hosts, one can explore while the other confirms earlier
results. Rotate roles to check that an apparent improvement follows the
candidate across machines. Keep builds off a host during timed runs.

Persist the next scheduled round, search state and remaining allowance.
Resume after interruption without replaying completed jobs. Use verified
development results to seed the next round within the approved search space.
Keep reserved confirmations separate. Show when workers are idle, paused,
out of eligible work or waiting for the next window. Stop automatically
when the overall allowance is spent or the schedule expires.

## Record format and planned extensions

Version every record. Keep the following information in private durable storage.
The website receives a [limited export](../docs/progress-website.md#publication-boundary).

| Record | Required information |
|---|---|
| Campaign | ID, question, start UTC, owner-approved candidate set, primary metric and direction, controls, limits, stopping rule, search method and seed |
| Series | ID, pinned reference and selection rule, evaluator revision, build and dependency identity, workload version, seed or fixed seed set, depth, cache and storage limits, I/O mode, machine profile and measurement method |
| Candidate | Immutable ID, parent ID if any, implementation revision or patch digest, parameters, hypothesis and proposed change |
| Job | ID, campaign, series, candidate, workload, pair and repeat IDs, execution order, required capabilities and reserved budget |
| Attempt | ID, job, lease version, private worker ID, state, UTC timestamps, monotonic durations, resource use, failure category and local artifact references |
| Evaluation | ID, attempt, verifier revision, correctness checks, completed work, raw metric values with units, paired deltas, uncertainty and decision |
| History event | Unique event ID, coordinator sequence, UTC timestamp, record ID, transition and optional superseded event ID |

A job is one independently repeatable unit. For timed comparisons it owns
both members of the pair on the same host. Preserve both measurements.
If either member fails, exclude the pair and record why. Retry the whole
pair under a new attempt. The [lease rules](../docs/decisions/0004-experiment-workers.md#scheduling-and-recovery)
prevent duplicate scoring.

Use an append-only event history. Corrections identify the superseded record
and reason. Rebuild current views by coordinator sequence. Worker clock skew
must not change which result counts. Associate each accepted measurement with
its completion time and show delayed ingestion explicitly.

## Outcomes and comparison

Track execution separately from evaluation and promotion.

- **Execution** proceeds from queued to leased to running. Terminal attempts
  are completed, failed, cancelled or expired. A retry preserves its predecessor.
- **Verification** is pending, valid or invalid. Only valid, complete results
  from accepted attempts enter comparisons. A failed trial stays visible.
- **Comparison** is improved, regressed, unchanged or inconclusive for each
  metric under the [comparison protocol](README.md#comparison-protocol).
  A valid result may improve bytes and worsen latency simultaneously.
- **Review** can retain the baseline, schedule confirmation, retire an idea
  or approve a replacement. A new baseline starts a new series. Preserve
  the old history and run an overlap comparison to explain the transition.

## Iterative search after E4

1. Freeze the reference, comparison rules, workloads and resource envelope.
   Establish noise and verify at least two reviewed variants.
2. Run an exhaustive or seeded sample of approved parameter combinations.
   Save the search seed, completed combinations and next position for restart.
3. In a separate equal-budget campaign, use verified development results to
   propose nearby variants. Reserve a share for unexplored ideas. Record
   lineage, rejected hypotheses and the reason for each selection.
4. Screen by correctness and simulation before file trials. Eliminate
   candidates that starve a database or exceed a resource constraint.
   Measure search cost as well as the best verified outcome per worker-hour.
5. Freeze a finalist before testing on reserved workloads. Confirm on another
   host when available. Label single-host evidence explicitly. Retire a
   reserved set if its results guide subsequent tuning.
6. Stop on the configured budget, cancellation or declared stagnation limit.
   Persist a decision even if nothing beats the reference. A scheduled next
   campaign draws its allowance from the preapproved total. A restart cannot
   reset consumed budget.

Search begins with parameter choices among trusted implementations. Generated
patches require the [separate isolation checks](../docs/decisions/0004-experiment-workers.md#trust-and-rollback).
Keep search, confirmation and historical observations distinguishable in every view.
