# E5 and 4d | useful reuse, no promotion

**Keep the defaults.** Second-touch admission recovered much of the
traffic lost by Q2 on repeated scans. The best finalist missed the
20% mixed target at both depths on both development and confirmation.
The extra machine provided a separate [ARM64 replay](reuse-screening.md#independent-arm64-replay).
All timed comparisons here ran on the original physical computer.

Read the [frozen design](reuse-study.md), [duration checks](precision-results.md),
[matched search curves](reuse-screening.md) and [full estimates](reuse-estimates.md).
Positive changes mean improvement. Compare within a pair. The reference
is the lower median of three alternating LRU/CLOCK file-byte pairs
in that cell. The reader and 32 MiB cap stayed fixed.

## Which idea survived screening?

The first pass gave 51 apparent successes across 288 evaluations,
counting repeated choices by independent arms. No full evaluation
among the 144 extensions passed both byte criteria. Adaptive found
a smaller worst loss than the other arms at matched time and count
in all three runs. Fixed reached a promising first pass sooner and
later supplied the strongest file finalist. Three runs cannot settle
which search method generalizes. Only the controls and downstream
validation were shared.

All finalists normally admit a page on its second observed miss and
force admission every eighth miss. A full-key tag uses 16 bytes.
The initial five workloads at depths 1 and 16 gave the following
median paired changes, summarized equally across ten cells.

| Selection | Tags | Slots | Cells losing over 5% bytes | Worst bytes | Mean bytes |
|---|---:|---:|---:|---:|---:|
| Fixed | 4,096 | 4,047 | 0 | +12.40% | +18.00% |
| Random | 16,384 | 4,023 | 0 | +9.01% | +16.94% |
| Adaptive | 8,192 | 4,039 | 0 | +11.64% | +17.53% |

The worst case broke the tie. Only **second-4096-8** continued.
The two partial panels remain unqualified. The other hypotheses,
ghost promotion and feedback, did not win an arm. They have simulation
evidence only. Current defaults and the original publication path remain
available without any tag allocation.

## Measured effects

The table uses paired percentage changes. The [estimates](reuse-estimates.md)
include absolute medians, inclusive quartiles, A/A bands, CPU, peak RSS,
A and B traffic, scan durations and all control panels.

| Workload | Depth | Bytes | A requests/s | A p99 | Interpretation |
|---|---:|---:|---:|---:|---|
| Mixed | 1 | +19.42 | +26.29 | +6.42 | Missed byte target |
| Mixed | 16 | +19.43 | +32.71 | +19.73 | Missed byte target, p99 unresolved |
| Repeat | 1 | +14.18 | +13.68 | +2.62 | Inconclusive |
| Repeat | 16 | +14.04 | +2.06 | −3.33 | Inconclusive |
| Alternate | 1 | +29.49 | +37.68 | +3.60 | Inconclusive |
| Alternate | 16 | +29.53 | +28.46 | +16.47 | Inconclusive |
| Fresh mixed | 1 | +19.75 | +26.99 | +14.17 | Missed byte target |
| Fresh mixed | 16 | +19.72 | +30.87 | +22.33 | Missed byte target |
| Fresh repeat | 1 | +14.16 | +14.86 | +5.47 | Inconclusive |
| Fresh repeat | 16 | +14.30 | +9.71 | +10.79 | Inconclusive |
| Reordered overlap | 1 | +11.88 | +13.88 | +4.92 | Inconclusive |
| Reordered overlap | 16 | +11.67 | +11.57 | +7.73 | Inconclusive |

Across 56 primary development cells, byte changes averaged +18.02%
with a worst of −2.83% on A alone at depth 1. A rate averaged +22.62%
with a worst of −1.83% on A alone at depth 16. A p99 averaged +8.57%.
Its worst was −7.97% on A alone at depth 16. That median failed the
guardrail, but the ±8.07% A/A band also makes the change unresolved.
A p99 remained inconclusive in 46 of 56 cells. These means describe
this workload mix. No average can rescue a failed cell.

Including confirmation, eight of 62 primary cells passed, all at depth 1.
Four missed the mixed target, one missed the A guardrail and 49 were
otherwise inconclusive. In total 52 had an unresolved primary metric,
including some misses. The six confirmation cells were opened only
after the finalist and parameters were frozen. Retire these inputs.
No result qualifies for a change.

### Where the bytes went

At depth 1 on repeat, LRU served 30,720 B hits, Q2 zero and the new
policy 28,821 per epoch. Second-touch needed 3,947 B reads against
LRU's 2,048, but reduced A reads from 18,660 to 13,825. Q2 instead
raised aggregate traffic 105.23%. At depth 16 Q2 cost 105.44% extra.
The new policy buys less A protection in exchange for preserving B.

The large jump near 2,048 pages partly reflects the control. At 2,049
pages LRU needed 18,671 A and 2,049 B reads per epoch at depth 1.
The candidate needed 13,844 and 3,952, saving 14.11%. At 2,176 pages
even the winning baseline, now CLOCK, needed 21,418 and 17,408 reads.
The candidate needed 15,913 and 4,198, saving 48.20%. Its absolute
read count increased. These observations do not locate an exact
transition. CLOCK won only the two 2,176-page calibrations. LRU
won or tied in the other 61 cells, including the diagnostic.

At depth 16 on mixed, direct buffered reads used 150.54% more bytes
but less memory. The observed five-cost frontier contained direct,
Q2 and the 4,096- and 16,384-entry finalists. The 8,192-entry setting
was dominated for that cell. Median candidate CPU was 5.25 s per
four-epoch member for the 4,096-entry finalist and 6.19 s for Q2.
Their peak RSS medians were 52.41 and 52.45 MiB. RSS includes the
measurement harness. Treat small differences and the frontier as
descriptive. It is unsafe to choose just the fastest observed result.

## Precision and operation

After the [two initial duration studies](precision-results.md), recalibrate
on the final binary. Each entry below shows A rate / A p99 noise percentages
for nine pairs. The long study uses at least four epochs.

| Depth | One | Four | Sixteen | Frozen length |
|---:|---:|---:|---:|---|
| 1 | 1.71 / 5.92 | 2.86 / 3.51 | 2.10 / 2.34 | 4 |
| 16 | 7.26 / 13.13 | 2.94 / 7.47 | 6.58 / 13.32 | 4, fallback |
| 4 | 6.12 / 17.54 | 5.01 / 14.64 | 3.22 / 8.87 | 16, diagnostic fallback |

The earlier WSL2 depth 16 result at sixteen epochs did not replicate.
The independent mixed A/A band at depth 16 reached 11.40% for p99.
A large apparent gain remained unresolved. Extending an already
unstable timing study alone is a poor next use of this host.

Use a clean native Linux checkout under WSL2 of
`8caf16aa87aec4f3adeb891ec2fc7b0715568a8c`, Rust 1.101.0 and
Python 3.12.3. See [operation and recovery](campaigns.md#operate-and-recover).
Use a new private root for replication.

```sh
python3 -m lab.slot
python3 -m lab.search --root runs/study init weekend --rounds 32 --seconds 115200 --cpu-seconds 1958400 --trials 24000 --disk-mib 12288 --memory-mib 2048 --pairs 13 --interval 1
python3 -m lab.search --root runs/study run
python3 -m lab.search --root runs/study verify
```

A test parent killed its own child during the first reserved control.
Restarting charged the lost 15 seconds and retried the same input.
A concurrent Windows slot request was refused. A pause after screening
drained the snapshot. Offline reconciliation verified 454 accepted
jobs before resuming the same journal. No physical reboot was performed.

The finished journal has 3,201 accepted jobs in 3,202 attempts. The
2,678 pairs include 81 duration, 189 calibration, 975 A/A and 1,433
comparison pairs. Separate noise checks extended 39 of 63 cells from
13 to 17 pairs. Both members completed all scheduled work, totaling
2,443,000,000 measured A requests and 763,822,080 B requests.
The slowest B scan was 1.365 seconds, below the ten-second ceiling.
All serial file-read counts agreed with the simulation. The journal
charged 10,096.62 occupied seconds including the interruption, 78,206.51
lane seconds, 2,307.57 MiB of attempts and 97.82 MiB peak sampled RSS.
The local SQLite copy added 27.15 MiB. Both short exploration runs
also reconciled 25 jobs each, on Windows and WSL2.

The monitor rebuilt the combined export byte-identically and passed
desktop and mobile checks including both signs, stale data and recovery.
The original private journal and artifacts stay on the worker.

## Next decision

Use the next physical host to test reproducibility of paired noise and
the A-alone penalty on fresh inputs. First qualify its memory and CPU
reporting, then validate private delivery and failover. Keep control
selection local and compare only signed changes. A short targeted
sweep between 2,049 and 2,176 pages can isolate the control transition.
Another wide search over the same 48 settings has limited value.
Keep the admission idea as an experiment. Defer sharding, shared
ownership and storage tiers until there is independent evidence.
