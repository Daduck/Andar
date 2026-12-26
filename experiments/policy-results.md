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
