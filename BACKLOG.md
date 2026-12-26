# AndarDB backlog

The [plan](PLAN.md) defines outcomes. This file tracks implementation work.
Unchecked items are pending. Ready items can start independently unless a
dependency is named. Link the evidence and decision when closing an item.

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
- [ ] Repeat one job on a second physical host and compare local deltas.
      Follow the [physical acceptance checklist](docs/private-pool.md#physical-acceptance-exercise).
      Verify distinct jobs, an independent mixed comparison and one late
      delivery after reassignment. Keep simulated groups separate.

### E4 · Improve candidates after E1–E2 and 4a

- [ ] Start with a fixed parameter sweep and a bounded adaptive search over
      the same approved policies. Record parent candidates and consumed budgets.
- [ ] Reserve trials for alternatives and independent confirmation. Test
      scheduled rounds, aggregate limits across restarts, stagnation, no
      winner and rollback to the last reviewed baseline.
- [ ] Before generated code can run, demonstrate isolation, an independent
      evaluator and rejection of altered inputs, scores or resource limits.

### 4b–4c · Separate policy and engine effects

- [x] Compare the current detector, a bounded reordering window and a
      probation policy such as 2Q or S3-FIFO. Include LRU and CLOCK, the
      [v2 controls](workloads/README.md#policy-controls-in-trace-v2) and equal total budgets.
      [4b findings](experiments/policy-results.md) retain defaults because
      protecting a single scan can penalize useful reuse.
- [ ] With the policy fixed, test only changes supported by profiles, such as
      shorter lock holds, shared pages, sharding or targeted wakeups. Charge
      retained pages to the budget and retest cancellation and pressure.

### 5a–5c · Establish where storage helps

- [ ] 5a · Run the [PostgreSQL pressure control](bench/postgres/README.md#planned-pressure-control).
- [ ] 5b · Simulate remote latency, bandwidth, request pricing, range grouping,
      retries and failures. Run the multi-database fairness matrix.
- [ ] 5c · Test an isolated memory cap and Linux direct I/O separately. Record
      alignment support, device counters and unavailable measurements. Verify
      logical outputs on ARM64 and repeat the SQL control on another host.

## Conditional on evidence

- [ ] 6a · Prototype the [manifest and layout alternatives](docs/decisions/0003-tiered-roadmap.md#layout-and-manifest).
      Test missing, stale, corrupt and partially published generations.
- [ ] 6b · Compare optional RAM and NVMe tiers. Test expiry, partial responses,
      retries, coalescing, waiter release and restart locally. Define explicit
      cost limits and obtain authorization before external trials.
- [ ] 7a–7b · Verify exported pages and trace coverage on pinned PostgreSQL 19.
- [ ] 7c–7d · Measure pass-through overhead and test shadow reads with
      generation and mutation accounting.
- [ ] 7e · Review the evidence for a frozen subset. Keep PostgreSQL authoritative
      unless a separate decision changes that boundary.

Variable-size compression, Zstd, asynchronous I/O, in-process FFI and persistent
cache recovery remain [deferred](docs/decisions/0003-tiered-roadmap.md#deferred-work).
