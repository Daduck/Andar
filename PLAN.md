# AndarDB research plan

The goal is to serve more PostgreSQL databases on one machine while keeping
small, frequent queries responsive during large scans. Build a lab where one
or more computers can test competing solutions over time. A read-only website
must show what improved, what regressed and which results remain uncertain.

## Starting point

Milestones 1–3 have [local evidence](experiments/first-results.md) for a
disposable PostgreSQL 19 control, deterministic replay and an immutable Rust
file reader. Serial reads improved on one workload. The gain weakened at
depth 16 under WSL2. Physical savings and SQL gains remain open.

E1, E2 and 4a are implemented locally. The [paired study](experiments/order-results.md)
separates lookup reordering from delayed cache insertion and quantifies the
cost of observation. Only one environment and depth met the joint mixed
target. The [4b comparison](experiments/policy-results.md) tested two more
policies with the engine fixed. Both lost heavily on repeated scans.
Retain existing defaults. Follow the [backlog](BACKLOG.md) for next work.

The [E3 pilot](docs/private-pool.md) adds opt-in workers, durable delivery
and resource group limits. [Two native computers](experiments/physical-pilot.md)
completed independent comparisons and recovered a lost lease.
A simulated group or a second OS on one host cannot satisfy that gate.

## First delivery

The [local campaign](experiments/campaigns.md#run-locally) runs CLOCK and
scan-resistant against LRU. The [website](docs/progress-website.md) shows
the full attempt history. The first demonstration recovered from a worker
crash with eight accepted jobs in nine attempts. A separate seed set
confirmed the direction of the mixed byte result. Windows and WSL2 then
provided two separate series on one physical host for the concurrency
diagnosis. E3 added a separate ARM64 worker.

## Continuous experimentation

| Step | Outcome | Evidence required to finish |
|---|---|---|
| E1 · One computer | Run multiple approved variants from a durable local queue under one resource budget. | Two variants, paired references, verified results, restart, pause, cancellation and budget exhaustion all work without a cloud account. |
| E2 · Progress website | Serve a persistent read-only history locally, refreshed after every recorded outcome. | A browser shows gains, losses, uncertainty and failures across restarts. Rebuilding the site from history reproduces the same data. |
| E3 · Multiple computers | Opt-in workers pull compatible jobs from one private coordinator. | Two real machines run different jobs, cross-check one candidate, recover a dropped worker and report a late retry without double counting. E1 still works offline. |
| E4 · Iterative search | Use previous verified results to propose further trials within approved limits. | A bounded search competes with a fixed sweep on equal resources. An independent rerun and reserved workloads test the finalist. Scheduled rounds resume without resetting limits. A campaign can end with no winner. |
| E5 · Sustained experiments | Compare fixed, random and adaptive choices at equal effort on one host. | Calibrate duration, run independent searches with recovery, track costs, uncertainty, negative results and progress over time in the monitor. |
| E6 · Sustained two-host experiments | Distribute distinct work and reproduce the same controls independently. | Measure a matched solo control and at least six hours of [two-host availability](experiments/protection-study.md), including recovery tests outside the window. |
| E7 · Physical scaling | Measure the marginal return on a third worker. | [Verified three six-hour windows](experiments/scale-results.md) and six matched orders. Use three workers for a long queue and two for these fixed short batches. |
| E8 · Research dashboard | Can the results outlive the controller? | [Private editions](docs/decisions/0017-private-dashboard.md) preserved [authenticated archive access](docs/private-dashboard.md#owner-outage-verification) while both collection and publication were stopped. |

[E4 and 4c](experiments/local-results.md) run on a single physical
computer. A deterministic sweep and a bounded adaptive search selected
the same policy. It lost heavily on repeated scans. The engine fast path
did not establish a robust benefit. Keep the existing defaults and test
useful reuse and measurement stability before widening the search.
Keep each timed candidate and its reference on the same machine.

### Dashboard milestones

This table is the source for the two dashboard tracks. Update the state
and next check here when evidence changes.

| Track | Step | State | Outcome or next check |
|---|---|---|---|
| Storage | 1–3 | Verified | Simulator and immutable file reader |
| Storage | 4 | Verified | Policies compared on independent inputs |
| Storage | 4g | Deferred | Blood replacement failed qualification |
| Storage | 5a | Verified | PostgreSQL pressure trials |
| Storage | 5b | Verified | Object cost and fairness model |
| Storage | 5c | Open | Attribute physical device bytes |
| Storage | 6a | Verified | Five immutable layouts checked. Keep the existing format |
| Storage | 6a.1 | Verified | Reuse helps scattered points but small handle budgets can serialize readers |
| Storage | 6a.2 | Verified | Both handle trials complete. Unstable tails and lower throughput veto a change |
| Storage | 6b | Verified | File counters matched the model. SSD writes can outweigh source savings |
| Storage | 6b.1 | Verified | Adaptive admission failed all 32 model checks. File counts matched through 8 GiB |
| Storage | 7a | Verified | Read frozen pages byte for byte |
| Storage | 7b | Verified | Trace coverage passed, timing failed |
| Storage | 7b.1 | Verified | Binary replay passed. Five of twelve stock pairs failed |
| Storage | 7b.2 | Verified | Fixed settings passed all eight cost comparisons in the split guest |
| Storage | 7c | Verified | Metadata forwarding qualified on the fixed 7c.3 fixture only |
| Storage | 7c.1 | Blocked | All 288 receipts verified. 7/8 SQL comparisons passed. Original drift remains unexplained |
| Storage | 7c.2 | Blocked | One of four calibration slots complete. Two refusals stopped the study |
| Storage | 7c.2b | Verified | Both holdouts passed. Worst required drift was 3.502% |
| Storage | 7c.3 | Verified | All eight SQL cost checks passed. Six medians showed extra cost |
| Storage | 7d offline | Verified | Independent release passed a single-owner replay. Live coverage is unknown |
| Storage | 7d.1 | Verified | Concurrent ownership and cancellation passed offline on two architectures |
| Storage | 7d.2 | Verified | Coverage failed at 4 MiB. Timing inconclusive. All 54 runs reconciled |
| Storage | 7d.3 | Blocked | Live observation needs a safe copy, enforceable source identity and coverage |
| Storage | 7d.4 | Verified | 15 scheduled checks passed. The PostgreSQL window was observed. SHARE failed |
| Storage | 7d.6 | Blocked | Offline cleanup and prefixes reproduced. Process load passed 10 of 15 checks |
| Storage | 7d.7 | Blocked | Fresh arrivals passed 15/15. Two endurance stages passed. At second 764 the hour trial missed 468 pages |
| Storage | 7d.7b | Verified | Restricted metadata decisions survived rollback controls. Live source protection remains open |
| Storage | 7d.8 | Verified | Independent reader progress prevented single-producer loss. Simultaneous release and stalled readers still overflowed |
| Storage | 7d.8b | Blocked | Reader pauses lost zero pages with help. Simultaneous restarts lost 7,745 and blocked endurance |
| Storage | 7d.8c | Planned | Separate scheduling gaps from reader service during bursts at the same 4 MiB |
| Storage | 7d.5 | Blocked | Require continuous source protection, verified bytes and sustained coverage before live copies |
| Storage | 7e | Blocked | PostgreSQL supplies all answers |
| Platform | E1–3 | Verified | Local recovery and private pool |
| Platform | E4–5 | Verified | Bounded search and replication |
| Platform | E6 | Verified | Sustained campaigns |
| Platform | E7 | Verified | Three physical machines |
| Platform | E8 | Verified | Permanent overview, protected archive and three-host reporting |
| Platform | E8.1 | Verified | Owner read the archive during an outage and matched two consecutive updates after recovery. Restart and rollback verified |

## Storage research

| Step | Research question | Evidence required to finish |
|---|---|---|
| 4a · Diagnose | Where does concurrency change the result? | Separate request ordering, cache insertion, lock waits, copies and wakeups. Quantify instrumentation cost and repeatability. |
| 4b · Compare policies | Which admission or replacement rule protects active data? | Compare current and new policies on identical traces and byte budgets with the engine held fixed. Include a no-change outcome. |
| 4c · Test engine changes | Which measured bottleneck warrants a change? | Hold the policy fixed. Measure one change at a time and rerun correctness and contention tests. Retain the simpler path if evidence is weak. |
| 4d · Recover useful reuse | Can a bounded history save repeated reads without sacrificing lookups? | Charge history to the cache cap. Explain sensitivity around capacity. Freeze settings before independent [file checks](experiments/reuse-study.md). |
| 4e · Physical replication | Which improvements survive a second machine and a different control? | Execute the [frozen study](experiments/physical-study.md). Verify independent inputs, signed effects, the transition and confirmation, including losses and unresolved cells. |
| 4f · Protect lookups | Can bounded admission keep B reuse without harming A? | [Test three mechanisms](experiments/protection-study.md) on both hosts and decide whether to proceed to 5a. |
| 4g · Implementation cost | Can Blood reproduce the Rust engine and improve local costs? | [Retain Rust](experiments/blood/results.md) after paired Windows comparisons. Qualify changes to file access separately. |
| 5a · PostgreSQL pressure | Does the problem occur on stock PostgreSQL 19? | Compare lookups alone and with scans under controlled memory pressure, with SQL answers, plans and I/O evidence. |
| 5b · Storage model and fairness | Which access patterns justify another tier? | [Completed model](experiments/object-results.md). Dense batching saved units, sparse reads overfetched and service parity failed. |
| 5c · Physical I/O and portability | Do logical improvements survive on independent hardware? | [Guest counters and ARM64 file](experiments/io-results.md) verified. Independent device attribution remains open. |
| 6a · Format and manifest | Does a new layout justify migration? | [Five layouts checked](experiments/segments.md#result). Range calls fell, metadata grew and the local trial showed no latency gain. [Keep v1](docs/decisions/0018-immutable-segments.md). |
| 6a.1 · File handles | What caused the local regression? | [Phase accounting and paired reads](experiments/handle-study.md) implicate file opens and contention. Keep reuse opt-in and retain checksums. |
| 6a.2 · Shared guards | Do two ways protect the range tail? | [The same-cap tests](experiments/handle-contention.md#results) found a throughput veto on macOS and an inconclusive primary on Windows. |
| 6b · Optional storage tiers | Is a local SSD tier worth its space and complexity? | [Model and file trials](experiments/tier-study.md#results) verified read savings with reuse and extra writes without it. [Keep both experiments opt-in](docs/decisions/0019-local-read-experiments.md). |
| 6b.1 · Online admission | Can recent history avoid last-pass writes? | [The fixed mix](experiments/adaptive-tiers.md#simulation-result) rejected the rule. [Five file budgets](experiments/adaptive-files.md#results) verified the extra writes. |
| 7a · Frozen pages | Can v1 preserve an exported subset? | [Verified two synthetic fixtures](experiments/frozen-results.md). Keep PostgreSQL authoritative. |
| 7b · Observed reads | Can the lab account for every relevant block? | [Complete on the fixture](experiments/observer-results.md). Replayed 22,320 page completions. [Larger scans](experiments/observer-widths.md) passed coverage with 16 MiB. The [guest stock control](experiments/observer-guest-results.md) failed timing qualification. |
| 7c–e · PostgreSQL integration | Can a bounded subset be observed and served correctly? | The [local rehearsal](experiments/forward-units.md#rehearsal-result) and [offline segment check](experiments/forwarding.md#offline-segment-result) passed. After [two interrupted trials](experiments/observer-forward.md#decision-after-the-replacement), the [physical matrix](experiments/forward-units.md#physical-result) failed to qualify. The [first calibration](experiments/restart-study.md#physical-stop) stopped. [Both holdouts](experiments/quiet-window.md#validation) qualified the pause and [all eight comparisons](experiments/forward-confirmation.md#physical-result) passed for metadata. The [live review](docs/decisions/0020-shadow-admission.md) rejected batch retention. [Single-owner replay](experiments/forwarding.md#independent-release-result) passed. [Concurrent ownership](experiments/concurrent-shadow.md#ownership-checks) passed offline. [Closed-loop coverage failed](experiments/concurrent-shadow.md#coverage). [Scheduled coverage](experiments/scheduled-shadow.md#normal-coverage) passed on bounded arrivals. [Source challenges](docs/decisions/0022-scheduled-admission.md) still block live copies. |

Schedule one study at a time per physical host. The
[duration study](experiments/precision-results.md) found substantial
variation by depth. The [E5 and 4d series](experiments/reuse-results.md)
recovered repeat hits but missed the mixed target on fresh inputs.
Keep the defaults. Independent ARM64 simulation matched for one
setting. E3 verified delivery and historical controls. The
[4e results](experiments/physical-results.md) reproduce mixed gains
below 20% and a depth 16 p99 cost against Q2 on repeat. The
[registered continuation](experiments/physical-study.md#addendum-after-the-arm64-confirmation-lease-expired)
finished with both workers. The original mixed loss remains excluded.
The [4f screen](experiments/protection-screening.md) selected shield-4,
pace-8 and weigh-3. The [sustained run](experiments/sustained-results.md) verified 100
campaigns and rejected shared calibration for qualification. Weigh-3
saved repeat bytes but failed to protect lookup p99 against Q2.
The [4g comparison](experiments/blood/results.md) retained Rust.
Blood is on hold. A [weekly review](BACKLOG.md#blood-review) can
reopen a focused evaluation if upstream changes remove a specific
blocker. The review runs independently of storage studies.
[E7](experiments/scale-results.md) measured a 30% gain from the third
worker on sustained work with fewer completions per machine-hour.
The [5a control](experiments/pressure-results.md) verified all three
memory states on two physical hosts. Fixed scans left hot pages resident
under pressure. No material lookup loss replicated. The high-load gate
failed on queueing and leaves saturation open.

The [5b decision](docs/decisions/0014-object-model.md) retains the reader.
No strategy established equal service across the competing databases.
The [5c guest result](experiments/io-results.md) isolated memory pressure
and read width. The portable file matched on ARM64. Device evidence
remains open. The [frozen controls](experiments/frozen-results.md)
and [7b traces](experiments/observer-results.md) cover a limited
synthetic workload. Three timing controls were noisy and one showed a
9.99% median loss. In [7b.1](experiments/observer-quiet-results.md),
five of twelve longer stock pairs missed the 5% limit.
[Binary capture](experiments/observer-binary.md#result) passed correctness.
The [larger fixture](experiments/observer-exposure-results.md) kept reads
active but missed the timing gate. Its A1 capture cost remains unknown.
[Split CPU placement](experiments/observer-placement.md#split-stock-result)
qualified a new matrix. The [first A2 cost test](experiments/observer-cost.md#initial-cost-result)
passed six of eight comparisons. The [fixed settings variant](experiments/observer-cost.md#fixed-settings-result)
passed all eight. [Offline range replay](experiments/observer-transport.md#frozen-replay-result)
verified bytes against the export only. Two early 7c trials stopped on
host activity. After [stock validation](experiments/quiet-window.md#validation),
[7c.3](experiments/forward-confirmation.md#physical-result) qualified
metadata forwarding. The [closed export exercise](experiments/observer-publication.md)
covered known changes only. [The live review](docs/decisions/0020-shadow-admission.md)
rejected retention until metadata acknowledgement. [Two reserved slots](experiments/forwarding.md#independent-release-result)
allowed independent release offline. [Concurrent exercises](experiments/concurrent-shadow.md#native-result) exposed loss under load.
[7d.4](experiments/scheduled-shadow.md#native-result) qualified one scheduled
threaded load. [7d.6](experiments/process-shadow.md) retained every normal
page across processes but missed the issue deadline at 16 producers.
[7d.7](experiments/transaction-seal.md) passed 15 fresh short cells
and two endurance stages. The hour trial filled the pool after 764 seconds.
[7d.8](experiments/lane-pressure.md) isolated head-of-line blocking and
reduced finite page verification time.
[7d.8b](experiments/reader-help.md#confirmation-result) covered a single
reader pause but failed simultaneous release. The next offline study
should distinguish scheduling gaps from reader service before a new design.
[Live admission](docs/decisions/0025-reader-assistance.md) still requires
database-owned protection of actual verified bytes and sustained coverage.
Keep the [dashboard](docs/progress-website.md#research-dashboard)
on one address and review its milestone text after each decision.
Keep [tier accounting](experiments/tier-study.md) separate from SQL
qualification. A device trial needs a new source-cost and write budget.
Live writes and recovery require a separate plan.

## Decisions after each experiment

1. **Correctness is mandatory.** Reject incorrect data, incomplete work,
   budget violations and failed recovery checks. Preserve the reason.
2. **Performance is a target.** Aim for 20% fewer bytes at the measured layer
   with at most 5% regression in active p99 and throughput. Apply the
   [comparison protocol](experiments/README.md#comparison-protocol) per workload,
   depth and database. A target miss cannot be reported as a pass.
3. **Research can finish with a loss.** Record the evidence, uncertainty and
   decision to retain, repeat, revise or retire the idea. Missing hardware
   leaves the relevant check open. Changing a default requires review.

[Work queue](BACKLOG.md) · [Storage decisions](docs/decisions/0003-tiered-roadmap.md) ·
[Campaigns](docs/decisions/0004-experiment-workers.md) · [Website](docs/progress-website.md)
