# AndarDB backlog

The [plan](PLAN.md) defines outcomes. This file tracks implementation work.
Unchecked items are pending. Ready items can start independently unless a
dependency is named. Link the evidence and decision when closing an item.

## E8 · Private dashboard

Follow the [operator guide](docs/private-dashboard.md) and
[hosting decision](docs/decisions/0017-private-dashboard.md).

- [x] Generate separate storage and platform tracks from the plan.
      Preserve signed results, exclusions and exact historical projections.
- [x] Sample three hosts with read-only probes. Distinguish stale status,
      explicit offline evidence, activity and historical guest checks.
- [x] Exercise loss and recovery in a local browser. Compare a static
      dry run and local object round trip. Model 3, 10 and 100 hosts.
- [x] Check DNS, Access, the identity provider and account headroom for
      [initial activation](docs/private-dashboard.md#private-activation-evidence).
- [x] Verify owner login, the private archive and anonymous challenges on
      all 39 static paths and the separate status address.
- [x] Compare two consecutive live samples with independent R2 reads,
      including object metadata, bytes, timestamps and all three hosts.
- [x] Deploy the split edition behind Access. Test the presentation on
      mobile and desktop and verify 41 private challenges after release.
- [x] Register a user logon controller and check the account usage forecast.
- [x] Verify [interrupted uploads](docs/private-dashboard.md#interrupted-uploads)
      and automatic browser recovery. Check anonymous access on all three
      hosts during the interruption.
- [x] Reconcile [two consecutive signed-in receipts](docs/private-dashboard.md#owner-browser-receipts)
      against all 40 static responses and the matching live samples.
      Confirm both uploads independently through R2.
- [x] Deliver a permanent overview, roadmap, machines and experiment
      pages. Verify the loopback timeline against the released projections.
- [x] Confirm the encrypted writer handoff and a supervised restart.
      Verify the [exact public introduction](docs/private-dashboard.md#permanent-edition)
      and all 52 private challenges after removing proxy injection.

### E8.1 · Operational checks

- [x] Deploy bounded job evidence. Check waiting and recovery on the
      live object and interruption with browser fixtures.
- [x] Observe [unattended restart](docs/private-dashboard.md#recovery-exercise-on-2027-01-02)
      after a real task failure.
- [x] Check a denied signed-in identity. The operator confirmed denial
      with a separate identity on 2027-01-02.
- [x] Exercise a full collector and writer outage, recovery and static rollback.
      Check anonymous access independently from another host.
- [x] Reconcile the [stale archive receipt](docs/private-dashboard.md#owner-outage-verification)
      from an authenticated second device.
- [x] Match [two consecutive fresh owner receipts](docs/private-dashboard.md#owner-outage-verification)
      after the interrupted watch.

## Verified locally

See the [local journal decision](docs/decisions/0005-local-journal.md),
[campaign and order results](experiments/order-results.md) and
[repeatable checks](AGENTS.md#verification). Completion records delivery
and diagnosis. The performance target remains unresolved across depths.

### E1 · Local campaign runner

- [x] Define a versioned [campaign and result format](experiments/campaigns.md).
      Add fixtures for a complete pair, a failed trial and a superseded result.
- [x] Wrap the existing CLI in a local runner. Queue LRU as reference and
      CLOCK and scan-resistant as distinct candidates. Reuse identical inputs
      and separate output directories. Verify before recording scores.
- [x] Persist attempts and remaining time, CPU, memory and disk limits.
      Test pause, resume, cancellation, process death and disk exhaustion.
- [x] Run the [first delivery](PLAN.md#first-delivery) with E2. Preserve a
      campaign summary and replay instructions without committing raw outputs.

### E2 · Progress website

- [x] Build the [read-only views](docs/progress-website.md) against E1 fixtures.
      Start with a timeline, current activity and a trial detail page.
- [x] Export approved fields from the local history. Test automatic refresh,
      coordinator restart, stale data and atomic replacement of a failed build.
- [x] Exercise the website acceptance cases in desktop and mobile browsers.
      Verify that no raw artifacts, private identifiers or execution controls
      are exposed.

### 4a · Diagnose concurrency

- [x] Add switchable instrumentation without changing cache behavior. Record
      original, dispatch, lookup and fill order. Join by event and shared read.
- [x] Replay the captured order. Compare scan admissions, A misses and bytes.
      Profile lock wait and hold time, page copies and waiter wakeups. Include
      the uncached path and quantify overhead with instrumentation disabled.
- [x] Implement A/A noise checks and alternating pairs. Emit median, spread,
      per-database latency, throughput and scan completion for the website.

## Next experiments

### E3 · Private worker pilot

- [x] Implement private worker enrollment, capability matching, leases and
      heartbeats under the [private transport decision](docs/decisions/0007-private-pull.md).
- [x] Test two workers, lease expiry, late and duplicate submissions, network
      loss and coordinator restart. Verify isolated machine histories.
      [Loopback and cross-OS checks](docs/private-pool.md#local-verification-record)
      cover the protocol on one physical machine.
- [x] Reconcile a separate native ARM64 [functional replay](experiments/reuse-screening.md#independent-arm64-replay).
      Keep different allocation counts visible.
- [x] Add native macOS probes, release checks, worker enrollment and monitor labels.
- [x] [Qualify a separate native worker](experiments/physical-pilot.md). Repeat one job
      on the second host and compare local deltas.
      Follow the [physical acceptance checklist](docs/private-pool.md#physical-acceptance-exercise).
      Verify distinct jobs, an independent mixed comparison and one late
      delivery after reassignment. Keep simulated groups separate.

### E4 · Bounded search on one physical host

- [x] Start with a fixed parameter sweep and a bounded adaptive search over
      the same approved policies. Record parent candidates and consumed budgets.
- [x] Reserve trials for alternatives and independent confirmation. Test
      scheduled rounds, aggregate limits across restarts, stagnation, no
      winner and rollback to the last reviewed baseline.
      See [local search](docs/decisions/0008-local-search.md) and the
      [one-host series](experiments/local-results.md).
- [x] Separate first-pass admission from demonstrated reuse near the
      2,048-page boundary. Include alternate and both hot-range shifts.
      Predeclare new confirmation inputs before tuning any setting.

### 4b–4c · Separate policy and engine effects

- [x] Compare the current detector, a bounded reordering window and a
      probation policy such as 2Q or S3-FIFO. Include LRU and CLOCK, the
      [v2 controls](workloads/README.md#policy-controls-in-trace-v2) and equal total budgets.
      [4b findings](experiments/policy-results.md) retain defaults because
      protecting a single scan can penalize useful reuse.
- [x] With LRU fixed, test the shorter publication path under pressure,
      cancellation and concurrent reads. Keep the [reference](experiments/local-results.md)
      because the joint latency and throughput target remains unverified.
- [x] Start with longer A/A members at depth 16. Measure noise against
      duration before spending more trials on engine changes. Keep
      instrumentation separate. Defer sharding and shared ownership.

### E5 and 4d · Single-host search and reuse

- [x] Test the [duration ladder](experiments/precision-results.md) on
      Windows and WSL2. Separate settling, observation and timing.
- [x] Charge history to the byte cap. Compare promotion, feedback and
      second-touch admission around fixed and relative range boundaries.
- [x] Run fixed, random and adaptive arms on three development inputs.
      Reconcile a lost reservation, pause, restart and verify the
      [matched comparisons](experiments/reuse-screening.md).
- [x] Surface planner cost, lineage, working set, gains, losses and
      uncertainty in the [monitor](docs/progress-website.md#precision-and-reuse).
- [x] Reconcile the [2,678 pairs](experiments/reuse-results.md) at both
      primary depths and diagnostic depth 4. Retire the three independent
      inputs. Retain the defaults and preserve all partial panels.

### 4e · Physical replication

- [x] [Preregister](experiments/physical-study.md) fresh mixed, repeat and
      A-alone checks, along with a matched test of completed work per hour.
- [x] Verify [330 predictions and native accounting](experiments/physical-screening.md)
      on both hosts.
- [x] Measure [precision](experiments/physical-estimates.md#precision)
      before judging p99. Keep common and locally chosen durations separate.
- [x] Test 2,049 to 2,176 pages against fixed and calibrated references.
- [x] Reconcile the [primary panels and matched queue blocks](experiments/physical-results.md).
      Show disagreement, subthreshold gains and terminal loss in the monitor.
      Retain existing defaults.
- [x] Finish the [registered continuation](experiments/physical-run.md#interrupted-confirmation).
      The Mac completed 46 repeat and 26 A-alone pairs after the group
      reservation expired. The separate supplement passed with 52 pairs.
      [Keep the original loss visible](experiments/physical-results.md#delivery-exclusions-and-budget)
      and retire all observed confirmation inputs.

### E6 and 4f · [Sustained experiments](experiments/protection-study.md)

- [x] Compare three bounded mechanisms with [independent search histories](experiments/protection-screening.md).
- [x] Implement the [private staged queue and audit](experiments/sustained-run.md).
- [ ] Reconcile complementary sensitivity grids and retain all losses.
- [x] Run matched solo and dual blocks and [six hours of dynamic dispatch](experiments/sustained-results.md).
- [x] Verify replay, availability, unique work and signed effects in the monitor.
- [x] Audit [both native confirmations](experiments/protection-confirmation.md) and prioritize 5a.
- [x] Budget for the observed 4e control cost and test disconnected delivery,
      pause, restart, expiry and delayed results on loopback.
- [x] Quantify shared control savings and disagreements on both native hosts.
- [x] Isolate the cost of protecting A on repeat against both LRU and Q2.
      Keep A alone at depth 16 as a guardrail given the divergent rate
      changes on the two native hosts.

### E7 and 4g · [Scaling and implementation cost](experiments/scale-language.md)

- [x] Verify [physical failover and late delivery](experiments/scale-pilot.md) between Windows groups.
- [x] Verify the third native setup and the three physical groups together.
- [x] Replay 108 matched campaigns and 191 long probes including drain with local calibration.
- [x] Review Blood tooling and run [serial differential checks](experiments/blood/README.md) on Windows.
- [x] Independently reproduce serial decisions and concurrent order checks on two Windows hosts.
- [x] Replay [paired file comparisons](experiments/blood/matrix.md) and [retain Rust](experiments/blood/results.md).
- [x] Verify recovery and native comparisons in the private desktop and mobile monitor.
- [x] Verify live group contacts in the journal and all three groups, progress and exclusions in the browser.
- [x] Report [marginal capacity, utilization and coverage](experiments/scale-results.md) before 5a.
- [ ] Revisit fixed batch assignment only if short turnaround matters.
      Compare equal counts with a pull queue on identical short inputs.
      Keep duration prediction out until idle time justifies it.
- [ ] After the SQL control, revisit independent Windows handles only if relevant.
      Require calibrated longer epochs, CPU accounting and a second resolved host.
      Avoid repeating the fixed-capacity link experiment without new evidence.

### 5a–5c · Establish where storage helps

- [x] 5a · Verify [residency, interference, recovery and settings](experiments/pressure-results.md)
      on two native hosts and retain [inconclusive effects](experiments/pressure-matrix.md).
- [ ] Before claiming high-load protection, isolate client scheduling
      and server service time. Calibrate below saturation independently,
      improve Windows A/A precision and extend the recovery window.
      Preserve the [failed 8,000/s gate](experiments/pressure-results.md#supplement-and-limits).
- [x] 5b · Reconcile the [multi-database matrix](experiments/object-matrix.md),
      costs, failures and [worst service](experiments/object-results.md).
      Keep the reader unchanged. No remote trial.
- [x] Keep a [fixed dashboard](docs/progress-website.md#research-dashboard)
      with study pages, network status and the current integration boundary.
- [x] 5c · Compare [Linux guest reads](experiments/io-results.md) at two
      memory caps. Verify the alignment control and both counter families.
- [x] 5c · Verify the portable file on [native ARM64](experiments/io-results.md)
      and compare the retrieved bytes with Windows.
- [ ] 5c · Measure physical device traffic only where the test device is
      isolated and its counters can be attributed independently.

### PostgreSQL read coverage

- [x] 7a · Verify [frozen synthetic pages](experiments/frozen-results.md)
      and generation isolation across two independent PostgreSQL 19 exports.
- [x] 7b · Record stock [visibility](experiments/visibility-study.md),
      including failed cold attribution and [prepared controls](experiments/visibility-prepared.md).
- [x] 7b · Match synchronous and asynchronous ranges to outcomes, check
      recovery, reconcile offline and [measure observer cost](experiments/observer-results.md).
      Timing qualification failed. Retain all comparisons.
- [x] Replay the remaining heap reads with two bounded caches, resetting
      between members. Keep [that control](experiments/observer-reuse.md)
      separate from live service.
- [x] Register [7b.1](experiments/observer-quiet.md) with a longer stock
      control and fixed-width observer candidate.
- [x] Check [all twelve stock pairs](experiments/observer-quiet-results.md).
      Five missed the stability gate. Do not time a candidate in this series.
- [x] Check [binary capture](experiments/observer-binary.md#result)
      for correctness, loss and fault recovery. Two matching offline
      replays covered all four cells. No candidate timing.
- [x] Register [7b.2](experiments/observer-exposure.md) before measurement.
- [x] Verify [sustained and cold reads](experiments/observer-exposure-results.md),
      stock stability and binary correctness. Six of 24 stock pairs failed.
      Keep the negative result and skip candidate timing.
- [x] Measure [actual request widths](experiments/observer-widths.md)
      across four buffer sizes. Retain the failed sweep. Verify the
      million-row follow-up by independent recount and ARM64 replay.
- [x] Register and implement the stock-only control with an offline
      width check and per-scan comparison against the same workload.
- [x] Run all [24 independent guest pairs](experiments/observer-guest-results.md).
      Keep the diagnostic result, four failures, two guest replays and
      independent ARM64 verification. No candidate timing.
- [x] Compare [repeated and restarted scan sequences](experiments/observer-guest-results.md#untimed-sequence-result).
      All 128 retained stream scans missed the floor. Keep restarts.
- [x] Test [per-member host activity checks](experiments/observer-activity.md)
      with synthetic events. Verify 144 host receipts against the guest
      and retain all five failures and both setup attempts.
- [x] Check [guest CPU and run queue time](experiments/observer-scheduling.md)
      on the backend and I/O workers. Retain the rejected study and
      distinguish two incomplete worker intervals from 48 intact backends.
- [x] Verify [worker creation and eight-scan boundaries](experiments/observer-groups.md)
      against 256 untimed and 1,536 measured scans. Keep all 32 scans
      and the original settings. Four pairs exceeded 5%.
- [x] [Check CPU counter resolution](experiments/observer-cpu.md#resolution-result)
      on a disposable fixture. Preserve the [rejected study](experiments/observer-cpu.md#result)
      and verify the single tied start independently. Only one sync
      pair exceeded 5%. The source of variation remains open.
- [x] [Check worker starts](experiments/observer-limits.md#snapshot-coverage)
      around the closing tick. Both readers agreed on 240 snapshots
      and 11 new workers. Keep ambiguous starts rejected.
- [x] [Alternate 8 and 128 KiB](experiments/observer-limits.md#result)
      with equal page counts and no SQL timing. The registered CPU
      pattern occurred in 22 of 24 pairs across both orders.
- [x] [Compare adjacent read limits](experiments/observer-reads.md#result).
      All 16 pairs with fewer reference completions cleared all
      three thresholds, even after excluding the first eight scans.
      The eight controls exposed a difference in request overlap.
- [x] [Check the 24 and 128 KiB controls](experiments/observer-reads.md#control-result)
      with one outstanding I/O allowed. Ordered ranges matched and
      overlap disappeared. All six predicted margins failed.
- [x] [Calibrate the read paths](experiments/observer-waits.md#cold-switch-results).
      Distinguish wait decisions, signals and voluntary switches.
      Check answers, ranges, worker lifetimes and lost records.
- [x] [Defer look-ahead at fixed limits](experiments/observer-waits.md#fixed-width-intervention-result).
      Seven of eight 24 KiB pairs met the joint rule. Both 128 KiB
      controls passed. Check the [pin allowance](experiments/observer-waits.md#connection-limit-result)
      when changing the size of the test database.
- [x] [Test shared buffers up to 1 GiB](experiments/observer-memory.md#sweep-result).
      Retain resident controls and [measure the CPU effect](experiments/observer-memory.md#cpu-result)
      of deferral at 16 and 128 MiB. Keep the early and late windows.
- [x] Measure a single client's prepared SELECTs without an added
      pause. Keep both noisy comparisons with [eviction](experiments/observer-memory.md#evicted-sql-result)
      and [retention](experiments/observer-memory.md#retained-sql-result).
      Exclude the unmatched retained profiles at 128 MiB.
- [x] [Hold the read limit at 128 KiB](experiments/observer-memory.md#fixed-limit-sql-result).
      Retain both noise failures. Compare [early and late drift](experiments/observer-memory.md#do-the-first-eight-scans-explain-the-drift)
      without excluding the first eight scans.
- [ ] Repeat the supervised stock wait study in a quiet window.
      Retain the rejected captures. Track involuntary switches in
      every eight-scan group, including [the early outliers](experiments/observer-waits.md#the-exception).
      Predeclare how to test scheduler effects without dropping pairs.
      Distinguish actual wakeups from signals before claiming exact counts.
- [x] [Compare CPU placement](experiments/observer-placement.md#placement-result).
      The slower 24 KiB member made more voluntary switches in all
      twelve pairs. Only 128 KiB passed the placement criterion.
- [x] [Recheck the four stock cells](experiments/observer-placement.md#split-stock-result)
      with split placement. All 24 pairs passed, including the first
      eight scans. Keep the 5% threshold and record new workers.
- [x] [Double the fixture](experiments/observer-placement.md#two-million-rows).
      Retained 512 MiB passed against 128 MiB. Keep the cold result
      inconclusive and retain its first eight scans.
- [x] [Verify bounded A2 capture](experiments/observer-placement.md#mapped-correctness-result)
      and [compare frozen ranges over a private stream](experiments/observer-transport.md#frozen-replay-result).
- [x] [Measure mapped capture cost](experiments/observer-cost.md) under
      split placement. Keep the two initial failures, interrupted
      attempt and eight passing fixed settings results separate.
- [x] Reject old responses across [known publication changes](experiments/observer-publication.md)
      on closed exports. A live invalidation source remains open.
- [x] 7c · Implement [live forwarding](experiments/observer-forward.md)
      and validate four peer controls. Audit sealed streams on two hosts.
- [x] [Recover the interrupted replacement](experiments/observer-forward.md#replacement-recovered).
      Keep both interrupted attempts excluded.
- [x] 7c.1 · Register [four independent units](experiments/forward-units.md)
      under [0016](docs/decisions/0016-range-observer.md#shorter-admission-windows).
      Require one combined verdict and retain all complete outcomes.
- [x] 7c.1 · [Rehearse the four units](experiments/forward-units.md#rehearsal-result)
      with simulated admission, interruption, replay and independent recount.
      [Show the four journals locally](docs/progress-website.md#local-forwarding-journals).
- [x] 7c.1 · [Capture each configuration](experiments/forward-units.md#physical-result). Verify
      all eight comparisons, queueing, CPU, copies, SQL answers and
      all 288 activity receipts. Recompute the complete matrix on ARM64.
- [x] 7c.2 · [Run the registered stock control](experiments/restart-study.md#physical-stop)
      through its stop condition. The shared audit retained both refused
      attempts. No choice or stability verdict.
- [x] Observe competing work by category and independently verify the
      [full admission window](experiments/quiet-window.md#admission-result).
- [x] 7c.2b · [Verify six fresh boots](experiments/quiet-window.md#validation)
      including both independent holdouts with schedule B.
- [x] Exercise the [offline handoff](experiments/forwarding.md#offline-handoff-result)
      under buffer reuse and backpressure. Keep live bytes disabled.
- [x] 7c.3 · Complete the [four physical units](experiments/forward-confirmation.md#physical-result).
      Recount all eight comparisons on the controller and ARM64.
      Retain the [unchanged thresholds](docs/decisions/0016-range-observer.md#after-the-stock-stop).

## Conditional on evidence

- [ ] Before claiming fairness, register longer windows for quiet tenants
      and wakeups. Separate priority from admission. Require parity against
      no report as well as a point report. Retain the sparse counterexample.
- [x] [Hold offers fixed](experiments/tier-study.md#fixed-workload-results) in the
      25 GiB simulation across seven budgets. Keep policy losses visible.
- [ ] A physical large-cache test still requires a larger source, capacity
      checks, OS residency, cache metadata and cost per protected database.

### Blood review

Keep Rust as the reference. Pause Blood development and benchmarks.
Once a week, compare [upstream releases and fixes](https://github.com/anomalyco/blood)
with the last review, starting from [4g on 0.0.25](experiments/blood/results.md).
Check compiler stability, ownership and lifetime checks, error recovery,
concurrent Windows reads and native macOS ARM64 support.

If a documented fix or newly supported capability removes a concrete
limitation, prioritize a focused retest. Record the version, evidence,
hypothesis and smallest relevant test. Otherwise leave the queue unchanged.
Any replacement still needs the [4g qualification criteria](experiments/scale-language.md#4g).

### Other conditional work

- [ ] Before generated code can run, demonstrate isolation, an independent
      evaluator and rejection of altered inputs, scores or resource limits.
      E4 and E5 accept only the compiled, reviewed parameter list.
- [x] 6a · [Sweep five immutable layouts](experiments/segments.md#result).
      Check missing, stale, corrupt and partially published generations.
      [Keep v1](docs/decisions/0018-immutable-segments.md) and retain rollback.
- [x] 6a.1 · [Isolate opens and contention](experiments/handle-study.md)
      with equal warmup and bounded handles. Keep the existing default.
- [x] 6b · [Compare direct, RAM and local SSD reads](experiments/tier-study.md).
      Check deadlines, retries, coalescing, storage errors, damage and restart.
- [x] 6a.2 · [Compare handle strategies](experiments/handle-contention.md#results)
      with equal caps. Keep both alternatives experimental.
- [ ] Check longer windows and reader scheduling before another tail study.
- [x] 6b.1 · [Score admission policies](experiments/adaptive-tiers.md#simulation-result)
      and [verify buffered files](experiments/adaptive-files.md#results)
      through 8 GiB. Keep 16 GiB simulated under the write ceiling.
- [ ] Before a device trial, register an independent tenant schedule, a source
      cost and a write limit. Account for OS residency. Keep the scratch tier
      [experimental](docs/decisions/0019-local-read-experiments.md).
      External trials need separate authorization.
- [x] 7d preparation · [Replay completed ranges through immutable segments](experiments/forwarding.md#offline-segment-result).
      Reject stale replies across rollback and account for partial completions.
- [x] 7d preparation · [Reject stale and failed responses](experiments/forwarding.md#offline-fault-result)
      on synthetic publications and compare the two native reports.
- [x] 7d preparation · Recount [timed page volume and batch retention](experiments/forwarding.md#retention-result)
      and record the [live decision](docs/decisions/0020-shadow-admission.md).
- [x] 7d · [Replay preallocated page copies](experiments/forwarding.md#independent-release-result)
      and terminal outcomes offline. Test ordering, loss, stalls and rollback.
- [x] 7d.1 · [Verify concurrent ownership](experiments/concurrent-shadow.md) and cancellation offline.
- [x] 7d.2 · [Freeze the capacity choice](experiments/concurrent-shadow.md#selection-before-holdout) and test wider synthetic ranges.
- [x] 7d.2 · Bound pending metadata and [reconcile native loss](experiments/concurrent-shadow.md#native-result).
- [x] 7d.3 · [Review live eligibility](docs/decisions/0021-live-shadow-review.md). No live trial qualified.
- [x] 7d.4a–b · [Replay fixed arrivals](experiments/scheduled-shadow.md) with independent service delays.
      Check coverage by width and reader. Require equal completed work before timing.
- [x] 7d.4c–d · [Probe verified offsets and challenge source isolation](experiments/scheduled-shadow.md#postgresql-result).
      Reject SHARE after a tuple lock changed a frozen page.
- [x] 7d.6a–b · [Reap suspended and failed peers](experiments/process-shadow.md#fault-result) and retire their mappings.
- [x] 7d.6c · [Challenge source lifetime](experiments/process-shadow.md#postgresql-result) through rollback, termination and crash.
- [x] 7d.6d–f · Reproduce [offline prefixes](experiments/process-shadow.md#integrated-result), reject the 10/15 load and close review.
- [x] 7d.7 · [Qualify paced arrivals](experiments/transaction-seal.md#fresh-result) on fresh, balanced schedules.
- [x] 7d.7 · Check bounded reuse with a suspended reader and a continuous two-second control.
- [x] 7d.7b · [Bind synthetic decisions to a restricted transaction](experiments/transaction-seal.md#source-result).
- [x] 7d.7 · [Reconcile all three stages](experiments/transaction-seal.md#endurance-result). The hour trial failed in second 764.
- [x] 7d.8 · [Isolate stalls and simultaneous releases](experiments/lane-pressure.md#results) and measure the full-page check at 4 MiB.
- [x] [7d.8b](docs/7d8b-plan.md) · Verify exclusive claims and retirement. [One reader pause passed, simultaneous release failed](experiments/reader-help.md#confirmation-result).
- [ ] 7d.8c · Measure observer overhead, runnable delay and actual reader service around the first refusal. Preserve absolute deadlines and the 512-slot pool. Use fresh inputs for a new remedy.
- [ ] Require fresh short qualification and 5/15/60 minute passes for any remedy.
- [ ] Prove protection against hint writes and lost ownership across actual verified bytes.
- [ ] 7d.5 · Require a new approval under [0025](docs/decisions/0025-reader-assistance.md)
      before any isolated live comparison.
- [ ] 7e · Review the evidence for a frozen subset. Keep PostgreSQL authoritative
      unless a separate decision changes that boundary.

Variable-size compression, Zstd, asynchronous I/O, in-process FFI and persistent
cache recovery remain [deferred](docs/decisions/0003-tiered-roadmap.md#deferred-work).
