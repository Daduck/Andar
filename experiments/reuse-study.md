# E5 and 4d | preregistration

Frozen before new measurements. See the [previous 843 pairs](local-results.md)
and [paired protocol](README.md#comparison-protocol). Keep all defaults.
Synthetic small profile, immutable local buffered files, original reader.
One physical slot shared between Windows and WSL2. Use a clean locked
release and one pinned evaluator per campaign. No cross-OS raw comparisons.

## Limits and safety

Phase ceilings are 172,800 occupied seconds, 2,937,600 lane seconds,
2,048 MiB worker RSS, 20 GiB experiment storage and 40,000 attempts.
Use at most 2 h, 122,400 lane seconds, 2 GiB disk and 500 attempts per
OS for initial precision work. Reserve up to 32 h, 1,958,400 lane seconds,
12 GiB disk and 24,000 attempts for a long WSL study. Keep the remaining
12 h, 734,400 lane seconds, 4 GiB disk and 15,000 attempts for checks
and recovery. Reduce ceilings for local availability. Debit failures and
lost reservations. Stop on corruption, unsafe resource use, cancellation,
exhausted budget, stalled search or completed plan. Keep partial evidence.
Exercise a controlled process loss and resume. No power changes or reboot.

## Precision before selection

Hypothesis: more measured requests per fresh-process member reduce
baseline variation. Compare LRU against itself on mixed seed 42, 32 MiB,
depths 1 and 16 primary and 4 diagnostic. Vary duration by grouping 1,
4 and 16 complete epochs per member. Each epoch uses a new reader and
the identical 20,000 A warmup, 100,000 measured A and 32,768 measured B
requests. Reset between scans. Use total measured requests / total
measured seconds, pooled request latencies, maximum individual scan
duration and summed file bytes. Never count epochs as independent pairs.
Report actual elapsed duration. The OS cache remains uncontrolled after
source verification. Track order, time, background load where available,
warmup, stabilization and process memory. Rotate lengths over repeats.
Include a separate settling pass experiment and separate instrumented
cost pairs. Never score probes. Contrast OS noise bands separately.

Run five alternating pairs per length and extend the entire depth to
nine if any five-pair A/A band exceeds 3% A rate or 5% A p99. Select
the shortest tested length meeting both goals, otherwise minimize the
larger band relative to its target, ties to shorter. For the long study
use at least four epochs to check stability over time. Recalibrate
on the final binary. Extension uses only the first five baseline pairs.
Freeze length and repeats before comparisons. Keep a noisy cell unresolved.
Use inclusive IQR, median, n, absolute levels, signed paired changes and
max absolute A/A quartile. The 3% rate goal is stricter than the existing
5% noise veto. Never change thresholds after looking at candidate outcomes.

## Policy hypotheses and workloads

Can bounded history recover second passes without admitting every cold
page? Compare three reviewed families independently on the original engine.

1. Ghost promotion. Remember evicted identities and protect a returning
   page immediately instead of sending it through probation again.
2. Feedback. Grow probation when evicted probation pages return. Shrink
   it when the protected queue loses useful pages.
3. Second-touch admission. Remember bypassed misses and admit on
   observed reuse. Test a bounded interval of unconditional admissions
   as a fallback for new hot ranges, including no fallback.

Use four bounded history sizes and four parameter choices per family.
Charge retained tags, queue state, indices, pages and flight buffers to
the byte cap. No dataset-specific behavior or look-ahead. Correctness
always uses full page identity. Keep LRU, CLOCK, exact, Window-32,
Resident 2Q, Q2 and direct as controls.

Use the twelve original schedules plus order-32, fixed ranges around
2,048 pages, relative ranges below, at and above usable LRU capacity,
two-pass then cold, short and long idle gaps in requests, partial
overlap, interleaved active ranges, partly randomized reads and hot
shifts. Relative sizes are fixed from the control for all candidates.
Simulate 16, 24 and 32 MiB. Check reverse-16 controlled replay with
warmup separate. Preserve every old input ID. Use 42 for development,
additional development traces 211, 223 and 227. Reserve previously
unused 97000381 mixed, 97000399 repeat and 97000427 with a new
partially overlapping, reordered return for independent checks only.
Retire those inputs after this series. Never select on a holdout.

## Search and promotion

Compare a balanced fixed sweep, a seeded uniform shuffle without
replacement and adaptive family/neighbor allocation. Use independent
arms and search seeds 29, 71 and 137. Rotate arm order. Each arm gets
equal screening time and evaluation caps per seed. First pass on mixed,
repeat, alternate and shift-during at 16 and 32 MiB. Extend half to
the full matrix and controlled replay. Fixed and random extend in
their original order. Adaptive explores at least every third choice,
then refines a strong family and extends the best half. Break ties in
declared candidate order. Give each arm a fresh record. Do not share
candidate results between arms. Reproduce deterministic checks twice.
Record parent, parameters, hypothesis, selection, cost and decisions.

Rank within a fidelity by fewer cells losing over 5% bytes, then better
worst signed savings, then higher mean. Track the non-dominated alternatives
and 20% mixed target separately. Report coverage, duplicates, best at
matched counts and occupied time, overhead, time to qualification and
stagnation per seed. Freeze one finalist per arm using the best full
development rank over seeds. Validate identical finalists once with
shared cost reported separately. Always examine the best new choices
even when all fail. Never promote automatically.

## File gates

At 32 MiB, verify complete answers and exact serial counts. Three
alternating LRU/CLOCK pairs choose the lower median byte reference per
cell (LRU ties). Use distinct A/A pairs for that reference, then matched
alternating pairs in fresh processes. First test mixed, repeat, alternate
and both shifts at depths 1 and 16. Extend the strongest policy on
development evidence (fewest byte guardrail violations, then worst and
mean bytes) across the remaining original controls and new reuse cases.
Include Q2 on mixed and repeat, direct on mixed and depth 4 diagnostics.
Freeze before opening the three reserved inputs at both primary depths.
Preserve incomplete or unsuccessful finalists as such.

Require complete A and B work, every B scan within ten seconds, at least
20% fewer mixed file bytes and at most 5% loss of file bytes on each
control and of A rate or A p99 in every primary cell, including fresh
confirmation. Compare unrounded values, apply existing noise rules and
reject unresolved primary changes for qualification. Report A and B
separately, CPU, peak RSS, budgeted cache bytes and the worst case.
Discuss the value of more computation even if no winner emerges.
