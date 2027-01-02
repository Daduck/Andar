# 7d.8b - Independent readers and burst recovery

Completed with a negative burst decision. Started at `e627cc1` on `codex/andar-storage-lab`. The current
[roadmap](../PLAN.md), [backlog](../BACKLOG.md), [worker contract](decisions/0004-experiment-workers.md)
and [0024](decisions/0024-endurance-admission.md) apply throughout.
Keep all work offline and synthetic. No pilot guest, live bytes, SQL
substitution or existing installation. No score opens 7d.5. A new
affirmative decision covering all independent prerequisites remains
mandatory.

## Starting evidence and objective

[7d.7](../experiments/transaction-seal.md) stopped the hour trial in
second 764 with 468 misses. Keep that failure. [7d.8](../experiments/lane-pressure.md)
removed 1,265 single-producer misses in finite controls. Grouped checks
reduced reader service time by 70.93% at depth 16. Simultaneous release
still missed 1,779 pages. A parked reader missed 1,723. The original
hour failure has no event trace establishing its cause.

Let a healthy reader safely complete unclaimed work when a peer stalls.
Keep 512 slots, 4 MiB payload, all 8 KiB comparisons, two readers and
20,000 ranges/s with absolute deadlines as the primary case. Address
the limiting operation directly. No extra cache, hidden pacing,
expanded queue, retries or relaxed cutoffs. Prefer simple Rust and
preserve the lockfile. Freeze each protocol before capture. Keep
negative, inconclusive and excluded observations.

## 1. Baselines

Replay the prior journals. On each eligible native host measure
sequential reads, writes, page and contiguous copies, full verification,
uncontended and contended atomics, thread and process handoff. Include
small and streaming working sets and producer/reader scaling. Calculate
bytes moved, core demand, cycles per operation and byte where supported.
Measure local ceilings and the remaining gap. Separate logical bytes,
physical traffic, clock estimates, busy time, waiting and elapsed time.
Never claim a DRAM ceiling from logical rates or compare raw host timings.

## 2. Bottleneck evidence

Review [shared ownership](../experiments/process-shadow.md) and current
source. Isolate blocking, reservation scans, publication, release,
extra copies, false sharing, contention, spin, oversubscription and
missed arrivals. Preserve a bounded history around the first high-water
crossing and rejection with ownership, timing, occupancy, queue order
and backlog. Measure observation overhead separately. State precisely
which ordering is known. Keep hypotheses separate from proven causes.

## 3. Ownership and selection

Compare the existing rotating grouped reader against at least three
alternatives, including shared selection, local work with stealing
and producer-local help. Consider bitmaps only with measured reason.
Use the simplest viable protocol. Each generation, publication and lap
must match. Claim before accessing pages. Preserve required order.
One active owner, one complete byte comparison, one release and one
acknowledgement per accepted item. Reconcile refusals separately.
Never steal active work on age or missing heartbeats. Retire on unknown
ownership. Prevent stale replies, ABA and overwrite on wrap.

Replace fixed reader parity in new replay records with positive evidence
of assignment and completion. Validate per-producer, reader, ordinal,
generation and width totals against independent inputs. Preserve old
replays. Reject duplicates, impossible order, mismatches and omissions.

## 4. Burst controls and optimization

Use 1, 2, 4 and 8 ms delays for one, several and all producers, one
and both readers and combined stalls. Sweep rates and actor counts.
Distinguish physically unavoidable overload from software loss. Show
arrival demand, release capacity and actual recovery. Record maximum
observed lossless rate, lost and matched pages, occupancy, service,
reservation, release and recovery times, p50/p95/p99/p99.9, CPU time,
bandwidth, cycles, synchronization cost, per-reader work, starvation
and fairness. Isolate overhead, iterate on measured bottlenecks and
retain only verified gains or necessary correctness changes.

## 5. Correctness

Test on native x86-64 and ARM64. Force competing claims, suspension
before and after reservation, during comparison and before release,
producer and reader death, late and duplicate responses, stale laps,
wrap, corrupt pages and references, missing acknowledgement, uncertain
owner, retirement under load, repeated startup and sustained contention.
Exercise deterministic schedules and generated cases where useful.
Document memory ordering and any unsafe invariants. Require independent
controller and ARM64 replay with revision, checksums and exits verified.

## 6. Qualification

Use the [paired rules](../experiments/README.md#comparison-protocol).
Freeze reference, candidate, workload, new independent balanced holdouts,
noise bands, costs and limits before qualification. Include warmup,
A/A, alternating pairs, inclusive quartiles and failed attempts.
Require zero losses with one delayed producer and with one parked
reader when physically feasible. Require measured burst improvement,
no unexplained misses or correctness failures and no material normal
regression. Report hardware headroom. Unknown evidence cannot pass.

Only a qualified finite design enters an experimental continuous path.
Recheck reuse, ownership and wrap first. Require 15/15 fresh normal
cells at depths 1, 4 and 16. Advance in order through 5, 15 and 60
minutes on the same frozen build. Independently audit each prior
journal before advancing. Preserve [all original budgets](../experiments/process-shadow.md#bounded-measurement)
and [window rules](../experiments/transaction-seal.md). No missed work,
saturation, growing queue or live leases at seal. At most 200 starts
over 1 ms per 20,000, final completion within 5 ms after each window's
last deadline and at most 16 MiB private growth. Stop at first failure.
Retain drain separately. Only a material new candidate with a new
protocol can reopen qualification. Continue useful offline diagnosis.

## 7. Physical execution

The controller owns implementation, baselines, analysis, Git and
publication. The native Windows worker owns primary timing, faults and
endurance. ARM64 runs its own builds, race and ordering controls,
baselines, native trials and independent replay. Use existing managed
SSH and RemoteCompute with fresh admission and monitoring. Household
activity has priority. Check resources, other work, power and thermal
constraints. Defer ineligible jobs and proceed elsewhere. Serialize
measurements on each host. No paid compute or new hosted jobs. Keep
credentials, host identities and journals private.

## 8. Reporting

Extend the [permanent dashboard](progress-website.md) with a protected
7d.8b page and overview. Report phase, active jobs, waits, machine
availability, comparable progress, costs and regressions, baseline
utilization, queues, reader balance, latency, throughput, losses, burst
recovery, endurance gates and next decision. Label estimates, calculations
and observations. Keep history and rollback, the public introduction,
owner-only access and existing cost limits. Verify desktop, mobile,
anonymous challenges, deployment, archive and fresh status samples.

## 9. Decision and delivery

Update English README, plan, backlog, results, protocols, runbooks and
dashboard documentation. Record a new ADR with alternatives, limitations,
safety, performance and stability. Validate Rust, Python, demo, browser
and journal replay. Commit small reviewed changes, sync the working branch
and verify the remote SHA. Close with a criterion-by-criterion result,
hardware gaps, evidence by role, open risks and next recommendation.

## Execution log

- Registered the plan before measurements. Replayed all preceding studies.
- Measured [native references](../experiments/reader-help.md#native-references) on three roles.
- Tested [ownership and interruption](../experiments/reader-help.md#ownership-and-interruption) on Windows and ARM64.
- Ran three initial alternatives, two inner-loop trials and a backlog variant. Retained all [scale and pause controls](../experiments/reader-help.md#scale-and-pauses).
- [Confirmation](../experiments/reader-help.md#confirmation-result) passed normal, resource, single-actor, latency and rate gates. Burst improvement and capacity failed. No continuous implementation, fresh 15/15 or endurance stage was eligible.
- Verified [independent replay](../experiments/reader-help.md#reproduction-and-audit), the [permanent dashboard](private-dashboard.md#reader-assistance-release) and the [no-go decision](decisions/0025-reader-assistance.md). The next proposal is a finite scheduling study.
