# 4b · How far can a cache policy protect A?

**Keep the current defaults.** The bounded detector recovered much of
the protection lost under concurrent lookup reordering. Resident 2Q
tolerated much wider disorder. Both lost heavily on repeated scans.
A good single-pass scan result is insufficient evidence for adoption.

The [protocol](policy-study.md) and [candidate decision](../docs/decisions/0006-policy-controls.md)
preceded the measurements. The study used revision `5eacdc8`, a locked
release build with Rust 1.101.0, synthetic small inputs and unchanged
reader synchronization, I/O and snapshot format. Windows and Ubuntu
under WSL2 share one physical machine. Deterministic runs used both.
The buffered timing series used WSL2, where the [4a result](order-results.md)
showed the largest loss. OS cache state was uncontrolled after writing
and verification. No inference about device traffic or SQL.

## Replay the original disturbance

Check the five v1 depth-16 observed scan-resistant members from each
environment. The table gives medians of B admissions and A misses,
respectively. Each counterfactual gets the identical permutation with
immediate fills and 4,055 available pages. Warmup is excluded.

| Environment and order | Exact | Window 32 | Resident 2Q |
|---|---:|---:|---:|
| Both original orders, independently | 7 / 9,421 | 7 / 9,421 | 32,768 / 9,731 |
| Windows dispatch | 16 / 9,421 | 7 / 9,421 | 32,768 / 9,731 |
| Windows lookup | 16 / 9,422 | 7 / 9,421 | 32,768 / 9,731 |
| WSL2 dispatch | 46 / 9,423 | 7 / 9,421 | 32,768 / 9,731 |
| WSL2 lookup | 30,438 / 19,485 | 1,886 / 9,583 | 32,768 / 9,731 |

WSL2 lookup caused 15,429 detector resets for the exact rule and 474
for the window. Resident 2Q admits cold pages but limits how much
protected data they can displace. Its A misses stayed stable across the
three orders. This replay cannot estimate latency or delayed publication.

## Deterministic controls

All 48 combinations of 12 workloads, two budgets and seeds 42 and 17
repeated identically within and across environments. All six paths were
included. Each cached path charged 230,979 bytes for metadata and flights
at 16 MiB (2,019 pages) and 330,743 at 32 MiB (4,055 pages). The
uncached path retained zero pages. Simulation counts 8,192 bytes per miss.

- At 32 MiB, seed 42 mixed, LRU required 53,002 reads and CLOCK 56,652.
  Exact and window each needed 42,189. Resident 2Q needed 42,499.
  Uncached read every measured request, 132,768 in total.
- With aligned groups of 16, exact required 53,002 and window 42,189.
  With groups of 64, window required 52,721, admitting 31,893 B pages.
  Under full shuffle both detectors required 53,002. Resident 2Q
  retained its 42,499 across all three workloads.
- At 16 MiB, seed 42 repeat, window reduced reads from 75,967 to
  60,121 and resident 2Q to 59,344. At 32 MiB the same pattern favored
  LRU with 20,708 reads against 42,086 and 42,499. Seed 17 reproduced
  both directions. The 2,048-page repeated range exceeds the smaller
  cache but can fit in the larger one. Bypassing useful reuse or losing
  it from probation is costly.
- Moving the A range during the scan reduced the seed 42, 32 MiB
  benefit to 17.9% for window and 11.9% for resident 2Q. On recurring
  hot B keys, resident 2Q saved 19.3% while window read slightly more
  than LRU. The data support different sensitivities to reuse and shifts.

## Buffered file comparisons

Each workload and depth used three separate calibration pairs, five A/A
pairs and five alternating pairs per comparison. Each row is independent.
The signed percentages below are medians of paired file-byte changes
at depths 1 / 16 on seed 42. Positive is better. Each read costs 8,200
file bytes. Table entries near zero are rounded. Timing evidence and the
joint guardrails must be evaluated separately.

| Workload | Exact | Window 32 | Resident 2Q |
|---|---:|---:|---:|
| Mixed | +20.4 / +1.9 | +20.4 / +19.7 | +19.8 / +19.8 |
| Order 4 | 0 / 0 | +20.4 / +19.8 | +19.8 / +19.8 |
| Order 16 | 0 / 0 | +20.4 / +19.2 | +19.8 / +19.8 |
| Order 64 | 0 / 0 | +0.5 / +0.4 | +19.8 / +19.8 |
| Shuffle | 0 / 0 | 0 / 0 | +19.8 / +19.8 |
| Repeat | −103.2 / −0.4 | −103.2 / −36.6 | −105.2 / −105.5 |
| Alternate | +20.6 / +1.6 | +20.6 / +29.9 | +19.8 / +19.8 |
| Shift during | +17.9 / +1.4 | +17.9 / +17.5 | +11.9 / +11.8 |
| Shift after | +18.8 / +1.8 | +18.8 / +18.3 | +18.2 / +18.2 |
| Recurring | 0 / 0 | −0.1 / +3.1 | +19.3 / +19.2 |
| Uniform | 0 / 0 | 0 / 0 | 0 / 0 |
| A alone | 0 / 0 | 0 / 0 | −0.2 / −0.2 |

The repeat control also failed the throughput guardrail at depth 1.
A throughput fell by 39.5% for exact, 39.8% for window and 41.9%
for resident 2Q. At depth 16 resident 2Q still lost 21.0%. The
window's recurring-scan A p99 median worsened by 7.6% at depth 16.
Apply A/A uncertainty before interpreting a timing direction. A noisy
result cannot demonstrate compliance.

Use the separate probe pairs to assess observation costs. At depth 16
on seed 42, instrumenting exact, window and resident 2Q reduced median
paired A throughput by 38.05%, 41.59% and 39.59% respectively. Do not
substitute instrumented latency for the comparison series.

## Confirmation and decision

The reserved seed 101 repeated the mixed campaign with fresh calibration
and all three depths. LRU won calibration across the study. The following
are **separate depth-16 series**, five uninstrumented pairs each. Brackets
give the inclusive paired IQR in percentage points. Neither a favorable
point estimate nor an improvement in one metric passes the joint target.

| Seed and policy | File bytes | A p99 | A throughput |
|---|---:|---:|---:|
| 42 · CLOCK | −6.88 [−6.90, −6.86] | +3.34 [−5.14, +14.51] | −2.04 [−9.95, −0.26] |
| 42 · Uncached | −150.53 [−150.57, −150.53] | +89.61 [+89.45, +90.24] | +134.71 [+132.86, +152.22] |
| 42 · Exact | +1.92 [+1.49, +4.08] | +10.83 [−4.71, +15.74] | +3.13 [−2.91, +5.47] |
| 42 · Window 32 | +19.73 [+19.65, +19.76] | +12.76 [+5.05, +20.75] | +32.13 [+22.19, +35.54] |
| 42 · Resident 2Q | +19.81 [+19.80, +19.81] | +2.96 [−0.26, +15.36] | +9.53 [+4.33, +10.24] |
| 101 · CLOCK | −6.80 [−6.82, −6.79] | +3.65 [+2.87, +7.75] | +0.80 [−1.81, +4.10] |
| 101 · Uncached | −149.71 [−149.71, −149.68] | +85.29 [+83.82, +86.27] | +111.84 [+95.28, +114.09] |
| 101 · Exact | +2.38 [+2.19, +2.81] | −14.81 [−14.87, −2.90] | −0.88 [−5.35, +0.96] |
| 101 · Window 32 | +20.27 [+20.16, +20.27] | +6.85 [+6.57, +7.84] | +23.06 [+22.81, +25.25] |
| 101 · Resident 2Q | +20.23 [+20.23, +20.24] | +6.41 [+4.96, +8.76] | +14.37 [+6.24, +14.72] |

A/A bands for p99 were 8.76% and 22.79% on seeds 42 and 101.
Throughput bands were 2.40% and 7.16%. The byte direction replicated,
but the 20% threshold did not. Both new policies missed it at depth 16
on seed 42. Neither can resolve the p99 guardrail on either seed.
At depth 1 window saved 20.40% and 20.76%, resident 2Q saved 19.82%
and 20.26%. Both throughput estimates were inconclusive there.
Diagnostic depth 4 saved 20.40% and 20.76% with window and 19.81%
and 20.26% with resident 2Q. The p99 guardrail remained unresolved.

### Absolute context

These are role medians on mixed seed 42 at depth 16. The LRU column
belongs to the window pairs. Each candidate had its own matched LRU
member. Dividing the column medians does not reproduce paired changes.

| Metric | LRU with window | Exact | Window 32 | Resident 2Q |
|---|---:|---:|---:|---:|
| File bytes | 434,575,400 | 426,236,000 | 348,819,800 | 348,491,800 |
| Rereads | 12,209 | 11,192 | 1,751 | 1,711 |
| A hits / misses | 79,735 / 20,265 | 80,752 / 19,248 | 90,226 / 9,774 | 90,269 / 9,731 |
| A p50 / p95 / p99 µs | 1.14 / 93.85 / 226.16 | 1.16 / 93.75 / 201.81 | 0.89 / 75.39 / 175.52 | 0.94 / 80.61 / 198.61 |
| A requests/s | 479,879 | 481,219 | 612,925 | 522,974 |
| B scan ms | 156.27 | 152.45 | 103.77 | 140.23 |
| B p99 µs | 330.18 | 266.12 | 247.57 | 324.16 |
| CPU seconds | 1.76 | 1.71 | 1.41 | 1.60 |
| Peak RSS bytes | 44,933,120 | 44,937,216 | 45,064,192 | 45,064,192 |

All 32,768 B requests completed with zero hits on this single-pass
workload. Across the 13 buffered campaigns 1,104 pairs were accepted
with zero failed or excluded attempts. The longest B interval was
0.935 s against a 10 s limit. The benchmark charged 1,335.45 worker
seconds and 10,888.62 lane seconds. Maximum recorded member RSS was
94,896,128 bytes. The outer watchdog sampled up to 109,199,360 bytes
including work outside measurement. The private WSL2 study occupied
about 8.5 GiB.
[Regenerate the complete estimates](policy-study.md#reading-private-evidence)
for all absolute values, individual pairs, exclusions and uncertainty.

### Next tests

- **4c** · Freeze LRU and the snapshot. Test a shorter cache critical
  section first. The fast uncached control under a warm OS cache and
  [4a observations](order-results.md) justify investigating coordination
  cost. They do not prove which operation causes it. Measure lock hold
  separately from uninstrumented throughput and recheck cancellation,
  pins, duplicate fills and bounded memory.
- **E4** · Keep exact, window, resident 2Q and both cached controls in a
  fixed comparison. Require repeated-range, shifting and shuffled cases
  before trying an adaptive search. Reserve new confirmation inputs.
  Seed 101 is now observed. No score changes a default or grants execution.
