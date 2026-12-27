# 4f | serial development results

Windows locked release 8fec678, [protocol](protection-study.md).
The three independent arms used six choices per seed, 54 evaluations
covering 30 distinct setting/seed combinations. All 69 grids including
15 control grids repeated byte for byte within the host. Each grid
contained 66 cells. Rechecking counts, digests and results for duplicate
proposals found no disagreement. Total occupied time was 127.56 s.
Fixed visited six settings, shuffled twelve and adaptive six. Fixed and
adaptive thus explored different subsets at equal evaluation counts.

Arm seconds include both passes. Worst and mean are signed percent
savings across each winner's grid against the lower serial miss total of
LRU and CLOCK. None of these winners had a cell losing more than 5%.
Stall counts choices after the last best rank. Rank on unrounded values.

| Seed | Method | Seconds | Best | Worst | Mean | Stall |
|---|---|---:|---|---:|---:|---:|
| 810101 | Fixed | 8.08 | weigh-2 | −2.66 | +21.93 | 3 |
| 810101 | Random | 12.78 | weigh-2 | −2.66 | +21.93 | 0 |
| 810101 | Adaptive | 13.70 | weigh-2 | −2.66 | +21.93 | 1 |
| 810103 | Fixed | 9.36 | weigh-4 | −2.67 | +24.81 | 0 |
| 810103 | Random | 11.58 | weigh-5 | −2.67 | +23.45 | 2 |
| 810103 | Adaptive | 9.72 | weigh-3 | −2.66 | +25.33 | 2 |
| 810107 | Fixed | 13.14 | weigh-4 | −2.67 | +25.65 | 0 |
| 810107 | Random | 9.67 | weigh-3 | −2.67 | +25.99 | 3 |
| 810107 | Adaptive | 12.77 | weigh-3 | −2.67 | +25.99 | 2 |

## Frozen choices

Retain shield-4, pace-8 and weigh-3 by the prespecified mean rank
within each family. Adaptive matched or led on these inputs. Three seeds
are insufficient to establish a general advantage.

Mean serial misses at 32 MiB after warmup, rounded to one decimal.
Cached controls use 4,055 slots. Second and all finalists use 4,047
slots including the cost of 65,536 bytes of history.

| Policy | Repeat A | Repeat B | Mixed A | Mixed B | A alone |
|---|---:|---:|---:|---:|---:|
| LRU | 18723.0 | 2048.0 | 20284.7 | 32768 | 9355.3 |
| CLOCK | 20418.7 | 12274.7 | 23901.3 | 32768 | 10395.7 |
| Direct | 100000 | 32768 | 100000 | 32768 | 100000 |
| Q2 | 9630.0 | 32768 | 9630.0 | 32768 | 9350.3 |
| second-4096-8 | 13789.0 | 3956.7 | 9842.0 | 32768 | 9605.3 |
| shield-4 | 13757.0 | 3955.7 | 9842.0 | 32768 | 9605.3 |
| pace-8 | 13712.0 | 4142.0 | 9842.0 | 32768 | 9605.3 |
| weigh-3 | 11444.3 | 4814.7 | 9733.0 | 32768 | 9604.7 |

Compared with second, weigh-3 reduced mean repeat evictions from
4,162.3 to 1,460.0. It exchanged about 858 additional B misses for
2,345 fewer A misses. Against LRU this saved 20.95–22.84% on repeat
and 19.82–19.96% on mixed. Shield barely moved the boundary. Pace
lost more B reads than it saved on A. Every finalist lost about 2.7%
on A alone. See the [native trials](sustained-results.md) for latency and concurrent file outcomes.

## Complementary development grid

The locked binary rejected the first proposed extra seed before producing
a result. The [amended slice](protection-study.md#complementary-simulation-check)
used the historical 4e development input. The Windows slice repeated eleven
grids twice in 25.06 seconds. The logical digest of its five control grids
matched the historical controls. No candidate had a loss above 5% in this
slice. Means and worst changes use the same local ranking as above.

| Setting | Worst | Mean |
|---|---:|---:|
| shield-1 | −2.90 | +19.21 |
| shield-4 | −2.90 | +19.21 |
| pace-2 | −2.90 | +21.18 |
| pace-8 | −2.90 | +21.49 |
| weigh-2 | −2.90 | +22.23 |
| weigh-4 | −2.94 | +25.13 |

The private coordinator collects native file receipts only. Keep the
separate macOS simulation slice unverified until its operator summary
can be reconciled. This check is outside the ranking and file gates.
