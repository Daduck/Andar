# E6 and 4f | two-host results

**Decision.** Keep the reader and cache defaults. Retain weigh-3 as a
useful experimental comparator. Keep separate calibration for qualification.
Proceed to [5a under controlled memory pressure](../bench/postgres/README.md#separate-buffer-residency-from-memory-pressure)
before spending another round on admission parameters.

## Scope

The [registered study](protection-study.md) began with a [serial screen](protection-screening.md).
Native Windows x86-64 and macOS ARM64 used locked
`ba0557217f7e7a93f3c04080877a18911fdc98e3`, one slot per physical
computer. The [operating guide](sustained-run.md) separates that release
from the analysis checkout. These are synthetic, buffered, 32 MiB file
trials. D1 and D16 are primary. D4 is diagnostic. Device traffic, OS-cache
hits and SQL effects remain unknown. A is the active lookup stream and
B is the reporting scan. Positive changes always mean better.

## Matched throughput

Five matched blocks each used two single-epoch mixed campaigns of 13
pairs each per mode. Each row compares equal work from the first grant
through the last acceptance, with dispatch, waiting and verification
included. Each dual block overlapped, each solo block was serial.
Durations are coordinator wall seconds.

| Block | Solo Windows | Dual pool | Change in verified work per hour |
|---|---:|---:|---:|
| 1 | 101.09 | 78.52 | +28.75% |
| 2 | 80.96 | 83.05 | −2.52% |
| 3 | 107.99 | 37.34 | +189.23% |
| 4 | 143.69 | 57.49 | +149.94% |
| 5 | 100.32 | 43.51 | +130.56% |

The paired median was +130.56% with inclusive IQR +28.75% to +149.94%.
Across all five blocks 130 pairs took 534.05 s solo and 299.91 s dual,
a **78.07% aggregate rate gain**. Charged worker time was 511.93 s and
405.10 s respectively. These estimators weight variable blocks differently.
One block lost ground. Five short comparisons cannot establish a six-hour
speedup. The [previous 59.83% gain](physical-results.md) used simulation.
Neither ratio predicts capacity on a third computer.

## Sustained availability and cost

The consecutive window ran on 27 December 2026 from 13:18:04 to 19:18:04
UTC. Both workers pulled jobs throughout. The final two probes finished
during a 17 min 42 s drain. There was no manual intervention in dispatch.
Coordinator contact times include polls and renewals. The longest gap
was 30.67 s on Windows and 30.55 s on macOS, below the 120 s limit.
Observed maximum gaps between leases within the window were 2.90 s and
1.99 s respectively.

| Work | Campaigns | Pairs | Distinct workload/input combinations |
|---|---:|---:|---:|
| Matched blocks | 20 | 260 | 10 |
| Primary | 24 | 1,932 | 12 |
| Independent confirmation | 6 | 708 | 3 |
| Disjoint probes | 50 | 2,800 | 50 |
| Total | 100 | 5,700 | 75 |

The six-hour window alone completed 78 campaigns, including 63 distinct
inputs and 15 independent repeats, or **10.50 new inputs per hour**.
Through the drain that became 65 distinct inputs in 6.295 hours, or
**10.33 per hour**. Counting campaigns equally obscures the difference
between 13 and 214 pairs. Pair counts also hide different epoch lengths.
The additional computer provided 33 disjoint probes plus its independent
panel while Windows delivered 17 probes and its own panel. A six-hour
solo run of this mix was outside the design. Its incremental rate remains
unmeasured.

| Window plus drain | Windows | macOS |
|---|---:|---:|
| Accepted worker seconds | 22,492.43 | 21,920.71 |
| Accepted time / elapsed | 99.25% | 96.73% |
| Comparison seconds | 14,833.98 | 14,520.90 |
| Calibration and A/A seconds | 7,658.45 | 7,399.80 |
| Lease time outside charged pairs | 116.27 | 51.06 |
| Time outside leases including final wait | 53.61 | 690.55 |

Lease overhead includes setup, dispatch, local bookkeeping and receipt
handling. It cannot isolate network cost. The full pool including matched
blocks charged 23,294.10 and 22,036.07 worker seconds, 213,004.82 and
185,759.09 lane seconds, and 3,008 and 3,392 MiB of retained reservations.
The highest reported benchmark RSS was 83.05 and 133.55 MiB. Maximum
scan durations were 2.54 and 3.34 s. Each active synthetic snapshot was
charged separately while in use. No budget or correctness stop occurred.

The coordinator accepted 47 Windows and 53 macOS receipts, all generation
one. There were no failed, expired, conflicting or duplicate submissions.
At cutoff two queued probes were paused and 44 definitions remained held.
Both workers polled for stop. Loopback recovery separately covered pause,
disconnection, restart, retry after expiry, redelivery, late completion
and duplicate protection. A suspended worker was represented by missing
contacts and an expired lease. No real sleep was induced during the window.
The [prior physical failover](physical-pilot.md) remains separate evidence.

## Calibration cost

Controls took 33.90% of accepted worker time during the window and drain.
This mix included many probes. The 62.5% in 4e came from a different
schedule. Use only the matched mixed and repeat D1/D16 panels below to
estimate the savings from sharing calibration and A/A across finalists.

| Host | Dedicated controls | Common controls | Potential saving |
|---|---:|---:|---:|
| Windows | 451.73 s | 192.51 s | 57.38% |
| macOS | 328.17 s | 128.85 s | 60.74% |

The chosen reference agreed in all 24 comparisons. At least one metric
class differed in 23, including eight with a change among bytes, A rate
and A p99. Six changed the local decision, all on repeat. For example,
the Windows weigh-3 D1 repeat A p99 band went from 1.16% shared to
10.40% dedicated. The shared panel passed and the dedicated panel was
unresolved. Other discrepancies went the opposite way. The panels also
sample different pairs, so this cannot isolate the cause of the noise.
The cheaper protocol failed the preregistered equivalence test.

## Protecting A

Each reported local contrast used five complete alternating pairs and
five local A/A pairs. The [confirmation tables](protection-confirmation.md)
include medians, inclusive quartiles, A/A tolerances and classification.
Use unrounded effects for the gates. The following ranges describe the
four local D1/D16 medians on the primary common panel. They do not pool
timings. Mixed and repeat selected LRU on both machines.

| Policy | Mixed bytes saved | Repeat bytes saved | A alone byte change |
|---|---:|---:|---:|
| second-4096-8 | 19.64–19.69% | 14.86–15.15% | −2.93 to −2.81% |
| shield-4 | 19.63–19.69% | 14.78–15.40% | −2.99 to −2.81% |
| pace-8 | 19.64–19.69% | 14.56–14.87% | −3.02 to −2.81% |
| weigh-3 | 19.73–19.90% | 21.27–23.45% | −3.01 to −2.82% |

Shield barely changed the observed trade-off. Pace lost enough scan reuse
to erase the benefit of protecting some A pages. Weigh reduced displacement
in simulation and improved repeat bytes. On fresh repeat D16 against Q2 it
reduced B reads by 87.32% on Windows and 87.17% on macOS but increased A
reads by 21.78% and 20.28%. More A misses remain a plausible contributor
to the tail cost. The experiment cannot assign all latency to eviction.

All three candidates missed the 20% mixed target on the primary panel.
The fresh weigh-3 mixed result reached 20.02% at D1 on both hosts and
20.05% at D16 on macOS. Windows D16 reached 19.96%. Three of four fresh
cells clearing the target cannot override the primary misses. On fresh
repeat, weigh-3 saved 22.44–24.45% against fixed LRU. Against Q2 at D16
all three candidates lost more than 5% in median A p99. All six primary
regressions resolved. In confirmation, the Windows weigh-3 loss of
28.12% was unresolved with a 5.23% noise band. The macOS loss of 14.49%
resolved. These are distinct from the otherwise positive A rate effects.

Q2 itself saved 20.07–20.12% on primary mixed. Direct reading increased
file traffic by roughly 150% there. At D16 the direct A rate improved on
macOS and regressed on Windows. The same byte behavior can accompany very
different lookup costs. Never infer disk savings from this panel.

### Sensitivity

The [primary matrix](protection-confirmation.md#primary-common-panel)
preserves every workload for weigh-3. At 2,049 and 2,112 pages the control
was LRU. At 2,176 it switched to CLOCK. The observed 50.70–52.20% gain
in the last case belongs to that reference. The 16-epoch probes preserved
this switch. Across their 18 mixed weigh-3 cells, 15 missed the byte
threshold, two passed the local gates and one remained unresolved.
Even 2,176 pages produced two A guardrail failures among 16 exploratory
weigh-3 cells. The probes did not enter finalist selection or confirmation.

Of 84 required primary and confirmation cells per candidate, 39 blocked
shield, 37 blocked pace and 37 blocked weigh. Each count records the first
local gate preventing qualification. Keep narrower gains as evidence.
Test [stock PostgreSQL](../bench/postgres/README.md#planned-pressure-control)
next to learn where a scan actually causes expensive physical reads.

## Review

Offline replay verified all 100 receipt digests and reconstructed the
requests, answers, controls, resource charges, decisions and release
order. A separate [oracle rebuild](sustained-run.md#rebuild-the-file-oracles)
on the pinned Windows release regenerated all 75 distinct inputs in
165.05 seconds. All 100 specifications matched, including the serial
predictions and regenerated snapshot digests. Two independent
2,217,624-byte exports matched the live snapshot.
Desktop and mobile browser checks covered the completed pool, all
receipts, matched controls, signed charts, missing data and restoration
after stale responses. The private network listener was stopped after
both workers completed. No deployment, public worker or SQL run occurred.
