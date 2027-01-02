# Experiment protocol

The [4b policy protocol](policy-study.md) extends the paired study with
versioned schedules, two byte budgets for simulation and two additional
policies. See the [private pilot](../docs/private-pool.md) for running
independent studies on more than one computer.

The [E4 and 4c design](local-search.md) freezes the single-host search,
reference selection, noise extension and independent inputs. Use the
[operating guide](campaigns.md#scheduled-local-search) to run it.

The [E5 and 4d protocol](reuse-study.md) tests baseline noise and the
cost of remembering reuse. It compares three search methods at matched
effort. See the [operator guide](campaigns.md#precision-and-reuse-search)
and [measurement decision](../docs/decisions/0009-reuse.md). The
[completed series](reuse-results.md) retains all negative and uncertain outcomes.

The [4e protocol](physical-study.md) freezes the candidate and inputs
for two native workers. See the [operating guide](physical-run.md),
[physical pilot](physical-pilot.md) and [results including the lost
confirmation](physical-results.md). The [campaign protocol](campaigns.md)
and [comparison rules](#comparison-protocol) apply to the local lab.

The [E6 and 4f protocol](protection-study.md) extends the file work with a
[bounded search](protection-screening.md), an [operating guide](sustained-run.md)
and [physical group limits](../docs/decisions/0011-sustained.md).
See the [completed study](sustained-results.md) and [local contrasts](protection-confirmation.md).

The [E7 and 4g protocol](scale-language.md) separates [worker scaling](scale-run.md)
from [native reader comparisons](blood/file-protocol.md). See the
[physical recovery pilot](scale-pilot.md), [E7 scaling results](scale-results.md)
and the [4g decision](blood/results.md).

The [5a protocol](pressure-study.md) measures PostgreSQL interference,
residency and recovery. See the [operator guide](pressure-run.md)
and [control decision](../docs/decisions/0013-sql-control.md). Read the
[two-host results](pressure-results.md), [paired observations](pressure-matrix.md)
and [supplemental design](pressure-supplement.md) separately.

The [5b protocol](object-study.md) freezes virtual resource sharing and
prices. See the [paired matrix](object-matrix.md), [results and replay](object-results.md)
and [decision](../docs/decisions/0014-object-model.md).

The [5c protocol](io-study.md) and [width control](io-width.md) produced
[Linux guest results](io-results.md). The same registration covers
7a. See the [cache control](frozen-cache.md), [stock visibility study](visibility-study.md),
[prepared follow-up](visibility-prepared.md) and [PostgreSQL results](frozen-results.md).
The [7b registration](observer-study.md), [range results](observer-results.md)
and [offline follow-up](observer-reuse.md) cover completions, faults,
observer cost and remaining cache opportunities.
[CPU placement](observer-placement.md) and the [mapped cost study](observer-cost.md)
separate stock repeatability from capture cost. See [offline transports](observer-transport.md)
for range replay, the [interrupted forwarding study](observer-forward.md)
and [publication control](observer-publication.md) before further integration.
The [6a buffered sweep](segments.md) compares five immutable layouts
with v1 and models whole-object overfetch separately.
The [handle study](handle-study.md) measures reuse under contention.
The [tier study](tier-study.md) compares deterministic predictions with
file accounting. See the [read path decision](../docs/decisions/0019-local-read-experiments.md).
The [four-unit protocol](forward-units.md) replaces the single uninterrupted
window for the next cost comparison.

## Simulation

The preselected comparison is [total source bytes](../docs/decisions/0001-lab.md).
See the [workload contract](../workloads/README.md) for generation and scheduling.

LRU promotes hits and admissions. CLOCK starts at slot zero, sets the reference
bit on insertion and hit, and clears a set bit on its first unpinned pass.
This is a synthetic second-chance model. The candidate uses LRU but skips fills
from the eighth consecutive ascending page in a stream. A discontinuity resets
the detector. Its 16 direct-mapped entries can forget a stream. Hits still
promote pages. Pinned slots survive eviction. When no slot is available the
request completes directly from the source.

Each run reserves a fresh directory. The two fixed profiles bound output
below 64 MiB per simulation. run.json records inputs and environment, with null
for unknown host properties. results.jsonl includes warmup and a recovery
subset of the after period. Exclude both rows from totals. For controls without
a scan, during is the corresponding middle interval. summary.csv includes
all measured requests. rereads.csv identifies each miss after an earlier load,
including warmup history. report.html uses 64 equal logical ranges for the maps.
Metadata counts inline cache state and arrays excluding the simulated payload,
allocator overhead and evaluator. failures.jsonl must be empty on success.

Keep raw output local. A replay verifies deterministic artifacts against the
generator and policies in the original executable. Keep that binary for
verification. Use the original build to read older artifacts. Both verify
and compare reject changes to the recorded build (including the executable
digest, embedded Git revision, toolchain and lockfile). File verification
checks rate and duration consistency and rejects invented device counters.
An isolated folder alone cannot prove who produced it or authenticate
plausible timing values. Scored work needs independent dispatch records.
For timing claims use an A/A check then at least five alternating pairs, report
median and spread, and keep hardware, warmup and offered load fixed. Never
clear a shared host cache for a trial. Candidate code has no permission to
edit the evaluator in future automated trials. A restricted process and
independent verification are prerequisites for running untrusted proposals.

## Buffered file protocol

The file command generates the same mixed trace and a fresh [snapshot](../docs/decisions/0002-snapshot.md).
The generation is the seed. Pages cycle through a repeated word, short
repeated runs and pseudorandom words. A separate pass regenerates expected
words by key without consulting the file or cache. It checks all stored pages
and every response for each policy and depth before timing. Timed readers
still verify the record checksum on every file read. The full byte oracle
runs outside timing.

Each child opens a fresh reader, warms on the A prefix and then measures the
rest. Run LRU twice, direct file access, CLOCK and the candidate in that order.
Direct means buffered I/O without an AndarDB cache. Each closed-loop worker
claims its next event from one atomic counter. Latency starts at dispatch
and includes lock, shared-read and file waits. No external arrival queue or
deadline is modeled. Throughput includes thread startup and sample collection.
At depths above one, observed order can vary. Always check completion counts.

Each cache charges inline state, fixed buckets, slots and 16 in-flight buffers
to the budget. A full flight table returns WouldBlock for a new distinct miss.
The mutex covers cache bookkeeping and page copies. I/O runs outside it.
Followers share a result or error. Unwinding a leader wakes its followers.
There is no timeout for a stalled OS read. The engine returns owned pages.
Caller stacks, allocator overhead, the OS cache, event vectors and measurement
buffers are outside the cache budget. Peak resident memory is process-wide.

Each result row records A, B and combined nearest-rank percentiles, warmup,
cache hits, shared completions and file reads. A file read requests 8,200
bytes including integrity data. Header, setup, full validation and log traffic
are excluded. CPU is the process-time delta around execution, sampled by a
helper outside wall timing. Short trials can fall below clock resolution.
Linux uses procfs and Windows uses process counters. Unavailable metrics are
null. Verification checks the snapshot, trace, answers, matrix, counts, cache
budget and summary, then replays serial hit counts. Timings and concurrent
interleavings cannot be reconstructed. Verify on the originating build and OS.

The separate codec command uses the same candidate in a single-threaded cache
without synchronization or flight buffers. It compares 8 KiB raw slots with
4 KiB LZ4 slots, charging the encoder table and scratch space to the same cap.
Oversized entries bypass admission. Compare only these two rows with each
other. Both run full byte verification before measurement.

See [first results](first-results.md) for positive and negative observations.

## Comparison protocol

These rules govern local campaigns. The current fixed-order file
command is an exploratory run. Its two LRU samples cannot establish a timing
winner. Use the same protocol on one machine and on a pool of workers.

### Freeze the reference

- Before running a candidate, record its hypothesis, primary metric, direction,
  workload, seed set, depth, resource limits, control workloads and noise rule.
  Keep the reference revision and evaluator fixed within a series.
- For the original mixed byte question, use the lower source-byte total of
  LRU and CLOCK at equal capacity. For a campaign, select the reference on
  a separate calibration run using the lower median byte count at each depth
  and profile. Break ties with LRU. Freeze that choice before candidate trials.
- Compare latency and throughput to that **same named policy** in the paired
  trials. Also show both cached controls and the uncached path where available.
  Do not construct a fictitious policy from the best value in each column.
  A campaign about a different resource must declare its own reference.
- Compare engine changes with the previous engine and a fixed policy. Compare
  policies on a fixed engine. Keep the original equal-slot simulation as a
  regression fixture. New policy comparisons charge metadata, ghost entries,
  retained shared pages, indexes and scratch space to equal byte budgets.

### Run and interpret pairs

Use depth 1 and 16 for primary comparisons and depth 4 as a diagnostic.
Each worker measures both variants on the same host, with fresh application
caches, matched OS cache conditions, warmup, request sequence and resource
limits. Record offered load separately from achieved throughput. For
closed-loop trials record concurrency instead of inventing an arrival rate.
For scheduled arrivals measure latency from the intended arrival, including
queue time. Keep these methods in separate series.

Run identical binaries against each other first (A/A). Measure instrumentation
overhead separately. For timing claims use at least five complete paired
trials alternating reference-first and candidate-first. Report individual
deltas, median, interquartile range and sample count. If A/A variation
obscures the target or results remain unstable, mark the comparison
inconclusive. Extend only within the declared budget. Show failed and
excluded attempts with reasons. Never discard an inconvenient valid pair.

For a positive reference value R and candidate value C, calculate one
improvement per pair before aggregating.

| Metric | Improvement |
|---|---|
| Lower is better, including bytes, GETs, p99 and CPU time | 100 × (R − C) / R |
| Higher is better, including throughput | 100 × (C − R) / R |

Report absolute values and units alongside percentages. A zero reference
has no relative delta. Missing data stays unavailable. The existing demo
CSV uses a different convention, candidate bytes **minus** reference bytes.
Derive website values from the original counts, never copy that signed
column into an improvement chart.

Record a per-metric tolerance from calibration before evaluation. For exact
deterministic counters use zero tolerance. For timing, classify the result as
improved or regressed only when the paired interquartile range lies entirely
above or below the tolerance band. Inside the band report unchanged. A
partial overlap, too few pairs or noise too large to resolve the guardrail
means inconclusive. This descriptive rule is not a statistical confidence
interval. Show spread even for favorable results.

### Decide what the evidence supports

Apply the [plan's targets](../PLAN.md#decisions-after-each-experiment) to
each required workload, machine profile and depth. Evaluate A p99 and
throughput per active database, including the smallest. Flag a decline over
5% in either metric on mixed, shifted, repeated-scan and uniform controls.
Report B completions, latency and elapsed scan time. Reject missing work.
Record a predeclared scan-time limit so slowing the scan cannot manufacture
a win. An unresolved comparison cannot pass the guardrail.

Track simulated source bytes, buffered file bytes, isolated device bytes,
remote bytes, GETs and modeled cost as distinct measures. For physical or
remote trials also compare against an uncached source under the same I/O
method. A RAM-resident control helps diagnose bookkeeping overhead. It
cannot establish physical savings. Never pool absolute timings across hosts.
Require confirmation on reserved inputs before recommending a new default.

### Concurrency diagnosis

Keep the original event ID through dispatch, lookup under the cache lock,
and completion and insertion after I/O. Record a global sequence at each
observation point plus the relation and shared-read ID. Mark hits, bypasses,
followers and failed fills explicitly. They do not all have insertion events.
Preserve the relative order of A and B when extracting per-relation views.

Replay the original and observed lookup orders at identical capacity. Then
account separately for fill order and overlapping misses. Compare detector
resets, scan admissions, A misses and source bytes. Serial replay alone
cannot reproduce concurrent latency. Compare instrumented and uninstrumented
builds before attributing an effect to the detector, lock or scheduler.

## Mixed order study

Hypothesis for [4a](concurrency.json) · Concurrent lookups may break the
sequential detector and admit more B pages. Contention may offset reduced
file traffic even when admission is effective. Hold the engine fixed.
Run the [coordinator](campaigns.md#run-locally) with `experiments/concurrency.json`
and alias `order`. Use a quiet host. Keep Windows and WSL2 runs separate
and sequential. Budget 1,800 worker seconds, 18,000 reserved CPU seconds,
512 MiB RSS, 3 GiB artifacts and 145 attempts including retries. The first
attempt includes source creation, validation of every page and untimed
full-answer replays for all four paths at all three depths. Check the
snapshot digest before every subsequent pair. The source fits in RAM.

Use small mixed seed 42, 32 MiB including cache and flights, fresh readers,
identical warmup and closed-loop demand. At each depth (1 and 16 primary,
4 diagnostic), pair LRU with CLOCK three times for separate calibration.
Freeze the lower median file byte reference, breaking ties with LRU.
Run five reference A/A pairs first. Then interleave five pairs each for
the other cached control, direct buffered reads and scan-resistant.
Finally pair each of the four paths with its own observed version five
times. Reverse each comparison on alternate repeats. Preserve both raw
members in the journal. Count incomplete pairs only as attempts.

Report median and inclusive quartiles of paired signed improvements.
Use the larger absolute A/A quartile as the tolerance for each metric,
frozen before interpretation. A tolerance over five percentage points,
fewer than five pairs, missing data or partial band overlap yields an
inconclusive comparison. The target requires a median byte gain of at
least 20%, no unresolved guardrail and no greater than 5% median
degradation in A p99 or A throughput. Require all B pages and at most
10 seconds from first B dispatch to last B completion per member.
B requests/s uses the entire measured interval, as does A requests/s.
This study alone cannot select a default across other workloads.

Each private order.csv joins original zero-based sequence and key to
dispatch after claim, mutex lookup, source return, publication under the
mutex and caller completion. Zero means absent. Flight IDs use the leader
lookup. Count scan discontinuities after the first B page. Replay original,
dispatch and lookup order with immediate fills, then replay actual interleaved
lookups and publications and check hit, admission, fill and shared counts.
A misses include followers. File bytes exclude shared reads. Lock times are
sums across threads. Condition waits include reacquisition. Copy counts are
logical 8 KiB transfers into or out of cache and shared buffers. Actual CPU
copy instructions and scheduler causes remain unknown. Observer overhead
includes collecting and merging records but excludes CSV output and replay.

## Latest controls

- [7c.2 stock calibration](restart-study.md#physical-stop) stopped before
  selection. [7c.2b](quiet-window.md#validation) independently verified
  a locked two-second pause on both holdouts.
- [7c.3](forward-confirmation.md#physical-result) passed all eight
  metadata comparisons. The [retention replay](forwarding.md#retention-result)
  exceeded 256 KiB in 93.09% of batches under the proposed release rule.
  Keep [live shadow reads on hold](../docs/decisions/0020-shadow-admission.md).
- [7d.1 and 7d.2](concurrent-shadow.md#native-result) verified ownership offline.
  Neither the locked 4 MiB strategy nor a 16 MiB control covered the
  full load. [7d.3](../docs/decisions/0021-live-shadow-review.md) remains blocked.
- [7d.4](scheduled-shadow.md#native-result) passed 15 scheduled controls.
  A [frozen heap changed under SHARE](scheduled-shadow.md#source-challenges).
- [7d.6](process-shadow.md) reproduces shared cleanup, prefix and source-loss
  checks. Five normal runs missed the issue deadline. Endurance did not start.
- [7d.7](transaction-seal.md) qualifies fresh arrivals and tests transaction
  identity. Two stages passed before [saturation](transaction-seal.md#first-failure).
  [7d.5](../docs/decisions/0024-endurance-admission.md) remains closed.
- [7d.8](lane-pressure.md) compares independent producer heads, reader
  stalls and full-page verification at fixed capacity.
- [7d.8b](reader-help.md#confirmation-result) verifies independent claims.
  One paused reader recovered. Simultaneous release failed qualification.
  See the [runbook](reader-help.md#reproduction-and-audit).
- [6a.2](handle-contention.md#results) compares shared guards at fixed caps.
- [6b.1](adaptive-tiers.md#simulation-result) scores online admission in a
  fixed model. [Sharded files](adaptive-files.md#results) check logical
  byte counts under independent resource limits.
