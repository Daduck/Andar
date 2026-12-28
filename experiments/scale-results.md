# E7 | When a third computer helps

**Use three workers for a backlog of independent, compatible probes.
Use two for these small fixed batches.** In six hours the third computer
raised accepted throughput from 70 to 91 inputs (+30%). With fixed
assignments it reduced the aggregate short rate by 7.78%. Both results
apply to this hardware mix, workload and schedule.

The [preregistered study](scale-language.md#e7) ran on 28 December 2026.
The [recovery pilot](scale-pilot.md) preceded all measurements. Each
worker used a separate physical machine, private root and native locked
Rust 1.101.0 release at `20dd1117f0ca44d82e6306ee809f4a05683734b7`.
The coordinator ran on Windows 1 (x86-64, 16 logical CPUs, about 62 GiB
usable RAM). Dual added macOS (ARM64, 15 CPUs, 24 GiB). Triple added
Windows 2 (x86-64, 16 CPUs, about 32 GiB). No guests counted as additional
machines. No Blood process ran in these measurements.

## Equal work, fixed assignments

Each mode completed 36 mixed inputs over six blocks. A block assigns
each eligible worker the same number of inputs and ends at the last
acceptance. All 18 batches reached their required concurrency. Rates
include selection and calibration. Each input cost 13 verified pairs.

| Workers | Seconds across six batches | Inputs/h | Pairs/h |
|---:|---:|---:|---:|
| 1 | 1368.80 | 94.68 | 1230.86 |
| 2 | 653.40 | 198.35 | 2578.52 |
| 3 | 708.49 | 182.92 | 2378.01 |

Signed rate changes use the same six seeds within each row. Aggregate
changes use total elapsed time. Quartiles use the inclusive convention.

| Order | 1 → 2 | 2 → 3 | 1 → 3 |
|---|---:|---:|---:|
| 123 | +137.30% | +0.28% | +137.96% |
| 132 | +120.45% | −23.45% | +68.77% |
| 213 | +102.52% | −6.76% | +88.82% |
| 231 | +100.14% | −6.73% | +86.67% |
| 312 | +96.94% | −1.78% | +93.44% |
| 321 | +97.36% | −3.37% | +90.71% |
| Median | +101.33% | −5.05% | +89.77% |
| Q1 to Q3 | +98.05 to +115.97% | −6.76 to −2.17% | +87.21 to +92.76% |
| Aggregate | +109.49% | −7.78% | +93.20% |

Windows 1 delivered the last receipt in all six dual batches. Windows 2
delivered it in all six triple batches. Each triple batch had to wait for
Windows 2 to finish its two inputs. That dependency limits how much
a faster worker can help. The short panel spent 2,839 of 3,603 worker
seconds on controls (78.78%). Keep local calibration given the
[earlier decision changes](sustained-results.md).

## Six-hour windows with work claimed on completion

Run order was triple, dual, solo. Each window had six hours of admissions.
Only complete receipts by cutoff count toward rates. Each probe contained
56 pairs. Drain means already dispatched probes that finished later.

| Workers | By cutoff | Inputs/h | Pairs/h | Rate change from one fewer | Contiguous prefix | Drain count | Extra seconds |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 24 | 4.00 | 224.00 | — | 24 | 1 | 575.29 |
| 2 | 70 | 11.67 | 653.33 | +191.67% | 70 | 2 | 480.32 |
| 3 | 91 | 15.17 | 849.33 | +30.00% | 90 | 3 | 788.27 |

For the **same first 24 inputs**, time to complete the entire prefix was
21,006.67, 7,359.87 and 5,794.98 seconds for one, two and three workers.
This gives +185.42% and +27.00% in rate. Counting all drained work and
charging its additional wall time still gives +28.76% for the third
worker. One triple acceptance had overtaken an earlier unfinished input
by cutoff. No duplicate execution was needed.

The third computer added 21 completions, or 1,176 pairs, within six hours.
It delivered 17 itself. The other two delivered 74 together versus 70 in
dual. The difference cannot all be attributed to the hardware addition.
Each long mode ran once at a different time of day. Schedules, workloads
and assignment rules changed together between short and long studies.
There is no causal estimate for a scheduler change alone.

Throughput per reserved machine-hour fell from 5.83 to 5.06 inputs
(−13.33%) when adding Windows 2. Prefer dual when spare capacity matters
more than elapsed time. These observations cannot establish energy
efficiency. Retain the simple pull queue for long backlogs. There is
little idle time for a duration predictor to recover here.

### Coverage and progress

Across all measured work, **299 receipts and 12,100 pairs** covered
130 distinct workload and seed combinations. Short controls contributed
36 distinct inputs and 72 repeats. Triple ran first and contributed
91 new inputs by cutoff (15.17/h) plus three in drain. Dual and solo
replayed subsets of that stream, adding zero first visits. Those 97
repeats test reproducibility and capacity. The 21-completion difference
measures capacity. The unique count already includes those inputs.

A record is a strictly better positive resolved median within the same
worker, workload, purpose, panel, depth and reference. Count each receipt
at most once per metric, using the window's own history. Gaps include
the boundaries. Values below are seconds. A new series can set a first
record, so more workers also create more opportunities to set records.

| Workers | Metric | First record | Record receipts | Longest gap | Final gap |
|---:|---|---:|---:|---:|---:|
| 1 | File bytes | 1177 | 12 | 4099 | 593 |
| 1 | Lookup p99 | 1177 | 12 | 4921 | 2269 |
| 1 | Throughput | 1177 | 14 | 3239 | 2269 |
| 2 | File bytes | 686 | 28 | 1889 | 1718 |
| 2 | Lookup p99 | 686 | 42 | 1840 | 107 |
| 2 | Throughput | 686 | 38 | 1845 | 107 |
| 3 | File bytes | 466 | 28 | 4318 | 4318 |
| 3 | Lookup p99 | 466 | 34 | 2902 | 1292 |
| 3 | Throughput | 466 | 34 | 2672 | 2672 |

Triple finished more inputs but set fewer lookup p99 records than dual.
Its last 72 minutes yielded no new file-byte record despite continued
work. A local improvement is exploratory. None qualifies a replacement.

## Reliability and cost

Each row covers one machine within one six-hour window. Occupancy is
time under lease, including validation. Idle is time without a lease.
The busiest group can spend substantial time waiting for I/O. CPU
utilization cannot be inferred from lease occupancy.

| Workers | Group | Accepted by cutoff | Occupancy | Idle s | Longest idle s | Longest contact gap s |
|---:|---|---:|---:|---:|---:|---:|
| 1 | Windows 1 | 24 | 99.66% | 72.74 | 4.33 | 30.33 |
| 2 | Windows 1 | 27 | 99.73% | 58.81 | 2.68 | 31.51 |
| 2 | macOS | 43 | 99.72% | 59.98 | 1.54 | 31.58 |
| 3 | Windows 1 | 28 | 99.78% | 47.86 | 3.11 | 31.46 |
| 3 | macOS | 46 | 99.74% | 55.73 | 1.35 | 30.12 |
| 3 | Windows 2 | 17 | 99.90% | 20.97 | 1.30 | 30.51 |

The longest interval with no lease anywhere in a long window was 1.32 s.
All three groups maintained contact during triple. There were
no measured losses, duplicate grants, failed campaigns or coordinator
restarts. The only expiration and late submission were deliberate in
the separate recovery pilot. Of 480 potential long probes, 191 finished,
six queued spares were paused at cutoff and 283 were never released.
Before dispatch the Mac went offline and needed waking. It stayed
available through its two windows. The trial demonstrates six hours on three
hosts. Recovery from future power loss remains untested.

For complete receipts including drain, the table sums local costs.
Worker seconds include controls. Measured CPU sums both timed members.
RSS is the largest individual benchmark process peak. Retained MiB
covers trial data, excluding temporary snapshots, transport and journal
files. Resource counters have platform-specific measurement boundaries.

| Workers | Group | Receipts | Worker s | Control s | CPU s | Peak MiB | Retained MiB |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Windows 1 | 25 | 22040 | 6887 | 19401 | 82.93 | 89.04 |
| 2 | Windows 1 | 28 | 21663 | 6761 | 19326 | 82.36 | 100.84 |
| 2 | macOS | 44 | 21986 | 7042 | 109465 | 128.86 | 155.28 |
| 3 | Windows 1 | 29 | 21577 | 6739 | 18763 | 82.71 | 103.76 |
| 3 | macOS | 47 | 21954 | 7039 | 112128 | 128.20 | 165.58 |
| 3 | Windows 2 | 18 | 22316 | 6983 | 23774 | 81.29 | 64.78 |

Long controls consumed 41,450 of 131,536 worker seconds (31.51%).
Across measured short and long campaigns the coordinator spent 26.86 s
handling claims, 5.63 s handling heartbeats and 14.04 s handling
submissions including verification. The timer excludes transport and
transaction commit. It does not isolate proof checking from other
submission work. These costs do not support adding a second coordinator.

Including recovery, charged time stayed below 73,500 seconds per group.
Windows 1 used 67,626.31 s, macOS 44,553.38 s and Windows 2 22,990.07 s.
Their disk charges were 9,600, 7,744 and 2,048 MiB against 11,520 each.
After measurement the private coordinator directory and Windows worker
directories contained about 94, 594 and 122 MiB respectively. The
Mac's original operator directory was isolated. Its total directory
size and the peak live filesystem footprints were not independently
measured. Keep reservations separate from observed retained bytes.

## Verification and next step

Follow the [runbook](scale-run.md#review) to replay a private journal.
The independent audit at `c704fc8` reconstructed every accepted proof
and verified the original late receipt, contact limits, stream prefixes,
costs and all budgets enforced by the pool. The operator separately
confirmed physical separation. Two offline exports with the three
native journals included matched the live snapshot byte for byte
(5,081,752 bytes). The browser checks covered the completed windows,
all three worker groups, signed comparisons, exclusions, stale data and
recovery at 1366 and 375 CSS pixels. Private logs, identities, paths and
credentials stay outside Git.

Codex and Gemini contributed through the same procedure. The software
checked the work independently of the assistant. The [two-host
reader study](blood/results.md) reproduced the deterministic decisions
but reached different timing verdicts. Neither study benchmarks an
assistant. Keep Rust and proceed to the [isolated PostgreSQL 19 pressure
control](../bench/postgres/README.md#planned-pressure-control) before
spending more time on scheduler or reader changes.
