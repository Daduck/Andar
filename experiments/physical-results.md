# 4e | physical replication results

**Keep the defaults.** On Windows x86-64 and native macOS ARM64,
second-4096-8 saved 19.69–19.74% of mixed file bytes against local LRU
at the primary depths. Both computers resolved the gain. All four
medians fell short of 20%. Repeated scans benefited, with a cost to
lookup latency against Q2. The registered continuation is complete.
One original mixed confirmation remains lost and excluded.

[Protocol and addendum](physical-study.md) · [Run instructions](physical-run.md) ·
[Serial grid](physical-screening.md) · [All estimates](physical-estimates.md) ·
[Earlier E3 pilot](physical-pilot.md)

## Scope and evidence

Both computers ran locked Rust 1.101.0 release builds of
`34944307ec42ea177b253db3df2c9825e1ddf8a7`. Each repeated the same
330 predictions twice. The logical results matched. The native pool
layout accounts for a 16-byte offset on cached rows. All slot counts
and byte caps survived. The file panel used the small synthetic trace,
a 32 MiB cache, buffered reads and a single worker per computer. A is
the active lookup stream and B the scan. Device traffic, SQL and
unobserved power or thermal conditions remain unknown.

Together the two groups finished all 20 scheduled simulation batches
and all 24 primary file campaigns before confirmation opened. Each group delivered
549 primary pairs, including 45 precision, 84 calibration, 180 A/A
and 240 comparison pairs. Each reported comparison uses five alternating
pairs. The slowest B scan in the accepted comparisons took 2.78 s,
within the 10 s limit. The [tables](physical-estimates.md#changes)
include local controls, diagnostic depth 4 and all ambiguous results.
Percentages are medians of signed within-host changes. Positive is better.
Do not compare raw levels between hosts.

Across 12 workloads at depths 1 and 16, each computer resolved 22 byte
improvements and two regressions. The agreement table separates the
two subthreshold mixed gains from the other 20 gains.

| Common four-epoch comparison | Both improved | Both regressed | Divergent | Unresolved on at least one host |
|---|---:|---:|---:|---:|
| File bytes, including subthreshold | 22 | 2 | 0 | 0 |
| A rate | 13 | 0 | 1 | 10 |
| A p99 | 11 | 0 | 0 | 13 |

On Windows, 13 cells passed the control guardrails and eight remained
inconclusive. On macOS, 14 passed and seven remained inconclusive. Each
host also missed both mixed targets and one A guardrail. Timing noise
and a median outside the allowed loss can coexist. For example, on macOS
at 2,176 pages and depth 16, A p99 against CLOCK was −6.08% and
inconclusive. Against LRU it was −12.57% and resolved.

## H1 · Mixed

| Input and host | File bytes at depth 1 | File bytes at depth 16 |
|---|---:|---:|
| Primary Windows | +19.74% | +19.69% |
| Primary macOS | +19.74% | +19.71% |
| Confirmation Windows | +19.67% | +19.63% |
| Confirmation macOS | Lost | Lost |
| Supplement Windows | +19.80% | +19.73% |
| Supplement macOS | +19.80% | +19.75% |

All measured byte effects in this table resolved against local LRU.
The depth 16 primary comparisons also resolved A rate and p99 gains
on both hosts. At depth 1 the Windows timing evidence remained unclear.
The independent supplement reproduced the byte gain below target and
resolved A rate gains at both depths on each computer. Only the macOS
depth 16 supplement resolved an A p99 improvement.
Q2 cleared the mixed byte threshold at both depths on both hosts but
failed to retain B on repeat. Uncached reads requested about 150% more
bytes on mixed. No candidate qualifies across workloads.

## H2 · Repeat

| Host | Depth | Bytes vs LRU | Bytes vs Q2 | A p99 vs Q2 |
|---|---:|---:|---:|---:|
| Windows | 1 | +14.99% | +58.14% | −16.67% unresolved |
| Windows | 16 | +14.75% | +58.31% | −34.08% resolved |
| macOS | 1 | +14.99% | +58.14% | −6.59% resolved |
| macOS | 16 | +14.94% | +58.13% | −13.36% resolved |

At depth 1, each epoch recovered 28,831 B hits against Q2 while
incurring 4,125 extra A reads. Against LRU it saved 5,026 A reads and
spent 1,889 extra B reads. These two mechanisms have different
implications for the lookup stream. The Windows confirmation at
depth 16 saved 14.29% against LRU and 58.23% against Q2. The macOS
confirmation saved 14.46% and 58.03% respectively. Against Q2 the
depth 16 A p99 loss reproduced on each host, 36.27% on Windows and
12.78% on macOS. The corresponding depth 1 confirmation estimates
were inconclusive on both hosts.

## H3 · A alone

The earlier [depth 16 concern](reuse-results.md) did not reproduce
consistently. Primary p99 changes against LRU were +1.40% on Windows
and +4.86% on macOS, both inconclusive. The independent Windows confirmation instead
resolved a −5.44% p99 change and a −8.41% rate change at depth 16.
On the same input macOS showed an inconclusive +1.26% p99 change
and a resolved +3.72% rate improvement. The rate changes thus point
in opposite directions. A p99 penalty remains a risk on Windows.
At depth 1 the primary rate regressed 6.70% on Windows and was
unchanged on macOS. A alone cost
2.83–2.90% more file bytes on the primary panel.

## H4 · The control transition

| B pages | Calibrated control | Depth 1, both | Depth 16, Windows | Depth 16, macOS |
|---:|---|---:|---:|---:|
| 2,049 | LRU | +14.43% | +14.76% | +14.91% |
| 2,112 | LRU | +12.91% | +13.18% | +13.26% |
| 2,176 | CLOCK | +48.03% | +48.24% | +48.13% |

From 2,112 to 2,176 pages the candidate's serial reads **increased**
from 19,077 to 20,226. Over the same interval LRU B reads rose from
2,112 to 28,833 and CLOCK B reads from 16,772 to 17,338. Against
fixed CLOCK at depth 1 the saving actually fell from 50.22% to
48.03%. Against fixed LRU it rose from 12.91% to 58.94%. The large
relative jump tracks loss of reuse in the control. See the [finer
grid](physical-screening.md#complete-development-grid) and the
[measured A and B counts](physical-estimates.md#requests).

## H5 · Duration and precision

At depths 1, 4 and 16, Windows selected 4, 4 and 1 epochs by fallback.
No tested length there met both the 3% rate and 5% p99 bands at any
depth. macOS selected 1, 16 and 4 epochs, each meeting both targets
on the ladder. A fresh macOS depth 16 local comparison still yielded
an 8.09% p99 band. Its +8.22% median had a lower quartile of +7.01%
and remained inconclusive. This panel and the common panel both used
four epochs with separate calibration.

Longer runs did not reliably narrow noise. Load and early-to-late drift
varied during the [precision ladder](physical-estimates.md#precision).
The earlier WSL2 results belong to a separate environment. Hardware,
OS and ISA changed together. These observations cannot isolate a cause.

## H6 · Throughput of the private queue

Eight simulation jobs per block ran once serially and once concurrently.
These represent 40 distinct jobs and 80 verified executions. The
coordinator measured from the first active event to the last acceptance
within each mode. The two leases overlapped in every concurrent block
and in no serial block. There were no rejected batches or retries.

| Block | First mode | Serial s | Concurrent s | Overlap s | Serial jobs/h | Concurrent jobs/h | Change |
|---:|---|---:|---:|---:|---:|---:|---:|
| 1 | Serial | 3.847 | 2.723 | 0.796 | 7,486 | 10,577 | +41.28% |
| 2 | Concurrent | 4.244 | 2.568 | 0.912 | 6,786 | 11,214 | +65.26% |
| 3 | Serial | 4.469 | 2.796 | 1.138 | 6,445 | 10,301 | +59.83% |
| 4 | Concurrent | 4.836 | 2.707 | 1.119 | 5,956 | 10,641 | +78.66% |
| 5 | Serial | 4.450 | 2.893 | 1.150 | 6,472 | 9,957 | +53.83% |

Median paired throughput increased **59.83%** with inclusive quartiles
+53.83% and +65.26%. Serial blocks consumed 21.845 wall seconds and
14.797 worker seconds (0.00411 worker hours). Concurrent blocks consumed
13.686 wall seconds and 14.157 worker seconds (0.00393 worker hours).
Summed lease time was 20.045 and 18.801 seconds respectively. The
residual above worker time was 5.248 and 4.644 seconds, including
dispatch, setup, delivery and verification. Serial gaps added 1.800 s.
These short blocks estimate queue throughput for this workload.
They cannot predict sustained capacity or database throughput.

## Delivery, exclusions and budget

On 2026-12-27 UTC the original journal reached 49 of 50 accepted
campaigns and 1,348 verified attempts, including 1,268 buffered pairs.
Windows finished three confirmations. macOS reported zero completed
pairs before the mixed lease expired at 01:23:43 UTC. The coordinator
recorded a late delivery at 01:28:22 UTC. It contributed no score.
The operator subsequently reported that the laptop had slept and
confirmed it was awake for recovery. The journal cannot establish
the exact sleep interval or the amount of offline work. Repeat and
A alone on macOS were paused before dispatch. After the original
group reservation expired, the operator confirmed readiness. The
coordinator accepted 46 repeat pairs before releasing the 26 A-alone
pairs. Both used the original release, enrollment and journal. The
full original audit still rejects the missing mixed receipt. Partial
inspection replayed all 49 accepted receipts and verified the matched
blocks.

A long live journal read during a worker gap also blocked coordinator
writes. Services restarted on the same journal with no active lease.
Subsequent inspections replay a private SQLite backup. The interruption
does not establish why the later lease expired.

The [registered continuation](physical-study.md#addendum-after-the-arm64-confirmation-lease-expired)
keeps the lost input retired. A fresh mixed supplement at
`88ce0d07f8f0b917365f46c5c149a1b6e9178428` uses its own journal.
Both computers delivered 26 verified pairs there. The separate audit
passed with 52 pairs. Worker identities matched the original hosts.
The lost input remains excluded. All observed inputs are retired
from future selection and confirmation. Across both 4e journals,
1,400 accepted attempts comprise 1,320 buffered pairs and 80 simulation
executions. The independent study results remain separate.

The combined private monitor covered 56 accepted campaigns including
the five pilot campaigns. It showed the two original mixed confirmation
cells as incomplete and both supplemental byte gains below target.
The 31 original rows and two supplemental rows fit desktop and mobile
layouts. After shutdown, two offline exports matched the live export
byte for byte. The E3 audit passed again, including independent
verification of the late outbox.

| Ledger entry | Attempts charged | Worker seconds charged | Lane seconds charged | Reserved MiB |
|---|---:|---:|---:|---:|
| Original Windows accepted | 687 | 4,424.16 | 37,356.80 | 11,200 |
| Original macOS accepted | 661 | 2,428.02 | 19,758.66 | 10,560 |
| Original macOS expired | 70 | 2,700.00 | 45,900.00 | 640 |
| Supplemental Windows accepted | 26 | 164.30 | 1,556.45 | 640 |
| Supplemental macOS accepted | 26 | 110.03 | 935.76 | 640 |

Expired charges are full reservations. Lane seconds are budget units.
Including the [E3 pilot](physical-pilot.md), each computer reserved
15,680 MiB within the 16 GiB artifact limit. Total charges were
5,839.39 worker seconds and 54,580.36 lane seconds for Windows and
5,646.18 worker seconds and 69,820.27 lane seconds for macOS.

Of the 7,098 worker seconds for accepted file pairs across the two
4e journals, 4,435 went to precision, control selection and A/A,
2,324 to primary comparisons and 339 to subsequent comparisons.
Calibration checks used 62.5% of accepted file time. The 15% planning
share applied to the overall ceiling, which remains well above actual
use. Allow for the observed mix before adding more variants.

## Decision

Retain second-touch admission as an experiment. Preserve the thresholds
and all losses. The fresh mixed result reinforces the original decision.
For a subsequent study, isolate the cost of protecting A when B reuses
pages and test a bounded admission rule against both LRU and Q2.
Measure sustained worker availability and delivery separately before
projecting overnight capacity. Keep the two physical groups independent
and reserve new inputs before selecting any settings.
