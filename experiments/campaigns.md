# Campaign protocol

A campaign runs several competing solutions under the same rules and
keeps the full history. The [standalone CLI](../README.md#run-the-experiment) also runs individual
workloads. The [private worker pilot](../docs/private-pool.md) supports
independent hosts. A [single-host search](#scheduled-local-search) can run unattended.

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

## Scheduled local search

Use one clean, pinned checkout. Launch from the repository root with
Python 3.10+ and the same Rust prerequisites as above. WSL users need
Windows Python available as `python.exe` through interop. Use `python3`
for the Linux commands. The following release build uses the same slot
as the workers.

```sh
python -m lab.slot
python -m lab.search --root runs/check init check
python -m lab.search --root runs/check run
python -m lab.search --root runs/check verify
```

Choose one new root per experiment. For an overnight series run the
following commands. The worker waits between windows in the foreground.

```sh
python -m lab.search --root runs/night init night --hours 22 6 --interval 60
python -m lab.search --root runs/night run
```

Use a second terminal for `python -m lab --root runs/night serve` and
open [the monitor](http://127.0.0.1:8765/). The server can restart independently.
For a multi-day schedule the following example allows 48 occupied hours.

```sh
python -m lab.search --root runs/long init continuous --hours 20 7 --interval 3600 --seconds 172800 --cpu-seconds 2764800 --trials 21000 --memory-mib 1024 --disk-mib 16384
python -m lab.search --root runs/long run
```

| Preset | Round cap per arm | Pairs before extension | Worker s | Lane s | Attempts | Disk MiB |
|---|---:|---:|---:|---:|---:|---:|
| check | 4 | Screening only | 180 | 600 | 24 | 128 |
| series | 6 | 5 | 3,600 | 60,000 | 1,200 | 5,120 |
| night | 10 | 15 | 28,800 | 460,800 | 3,600 | 8,192 |
| continuous | 12 | 101 | 172,800 | 2,764,800 | 21,000 | 16,384 |

All presets stop when the finite plan ends. No automatic replenishment.
Each arm has 120 occupied screening seconds and the same round cap.
Default worker RSS cap is 1,024 MiB. Use `init --help` for overrides.
Hours use UTC, inclusive start, exclusive end. The default is 0–24.
An interval in seconds separates completed screening rounds. Five rounds
without a new best in either arm end exploration by default. Change
`--patience` before initialization. File validation then runs within
the remaining total allowance. Each cell has three calibration pairs.
Noisy or short A/A cells get four extra repeats. Mixed observer checks
always use five pairs. Read the [preregistered design](local-search.md)
before interpreting the results.

### Precision and reuse search

Use the same guarded release build, fresh roots and foreground worker.
These are opt-in experiments. Run them sequentially. Start with the short
screening check. Then run the precision study on each available OS and
choose a single environment for the longer experiment.

```sh
python -m lab.search --root runs/explore init explore
python -m lab.search --root runs/explore run
python -m lab.search --root runs/explore verify
python -m lab.search --root runs/precision init precision
python -m lab.search --root runs/precision run
python -m lab.search --root runs/precision verify
python -m lab.search --root runs/overnight init overnight
python -m lab.search --root runs/overnight run
python -m lab.search --root runs/overnight verify
```

| Preset | Rounds per arm and run | Pairs before extension | Worker s | Lane s | Attempts | Disk MiB |
|---|---:|---:|---:|---:|---:|---:|
| precision | Baseline only | 5 | 7,200 | 122,400 | 500 | 2,048 |
| explore | 4 | Screening only | 600 | 1,200 | 40 | 256 |
| hour | 12 | 5 | 3,600 | 61,200 | 2,000 | 5,120 |
| overnight | 24 | 5 | 28,800 | 489,600 | 6,000 | 8,192 |
| weekend | 48 | 9 | 172,800 | 2,937,600 | 24,000 | 12,288 |

These names describe upper limits. A short budget can expire partway
through validation. Verification reconciles the recorded work, including
a partial run. Check the terminal state and coverage before interpreting
any verdict. The [study](reuse-study.md) sets separate aggregate ceilings
across all its roots. A single journal cannot enforce other roots' limits.

Precision compares three durations per depth and keeps separate settling
and observer measurements. The reuse presets follow [ADR 0009](../docs/decisions/0009-reuse.md).
Explore checks one development run. The longer presets use three runs.
Use an even `--rounds` between 2 and 48, `--arm-seconds` (default 900 per
arm per run) and `--patience` (default 48). Check for stagnation every
second round. Stop adding first-pass settings when no arm improves for
that many rounds. Extend half of the completed settings per arm. A hard
budget stop never fabricates missing evaluations. The next stage assesses
the best full result from each arm. Additional file work is shared for
identical finalists. No worker automatically installs, schedules a system
task, changes power settings or restarts after reboot.

### Operate and recover

Use the same root throughout. Substitute the current root for `runs/night`.

- `python -m lab.search --root runs/night status` reads the last state.
- `python -m lab.search --root runs/night pause` drains one active attempt.
  Wait for the worker to exit. Ctrl+C during a measurement interrupts it.
- `python -m lab.search --root runs/night resume` starts the paused worker
  in this terminal. After a crash or reboot use `run` on the same host,
  checkout and binary. The journal charges the entire lost reservation
  before the worker retries the job. A paused queue stays paused.
- `python -m lab.search --root runs/night cancel` permanently stops the series.
  Hard failures, including failed verification and exhausted disk, also
  stop work. Keep the failed root. Correct the cause before starting a
  separate campaign with its own allowance.
- `python -m lab.search --root runs/night verify` replays the journal while
  idle and reconciles each accepted snapshot, input digest, simulation,
  pair and diagnostic totals with the retained files. This needs the whole
  private folder. The website only needs its SQLite history.

A trial is a control, candidate screen, snapshot, preflight or complete
pair. Charge monotonic attempt time, including verification and failed
attempts. Reserve up to 60 seconds for snapshots and preflights and 15
otherwise. Do not start in the last minute of a window. The CPU allowance
charges one lane per reader plus a helper for the duration, with one
reader for serial work. Keep at least 16 MiB free beyond each reservation
for the journal. Disk admission includes retained logical file sizes,
journal pages and lost reservations. Allow extra filesystem space for
allocation overhead and exports. RSS is sampled as in the local runner.
Keep builds, manual checks and unrelated work outside measurement hours.
Use the [guarded build](../docs/decisions/0008-local-search.md) on both
operating systems. These limits assume trusted code and local storage.

### Future multi-host operation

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

## Iterative search

1. Freeze the reference, comparison rules, workloads and resource envelope.
   Establish noise and verify at least two reviewed variants.
2. Run an exhaustive or seeded sample of approved parameter combinations.
   Save the search seed, completed combinations and next position for restart.
3. In the equal-budget adaptive arm, use verified development results to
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
