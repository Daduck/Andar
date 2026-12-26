# E4 and 4c | one physical host

**Retain the baseline.** The two search arms converged on the same
probation policy. A repeat scan more than doubled its buffered file
traffic relative to LRU. The shorter publication path did not establish
a joint rate and latency benefit. Neither qualified for a combined test.

See the [preregistered rules](local-search.md), [paired estimates and noise
bands](local-estimates.md) and [operating guide](campaigns.md#scheduled-local-search).
All evidence below is local. Positive percentages indicate improvement.
The measurement is the median of signed within-pair changes. Separate
absolute medians can move in the opposite direction.

## Reproduce the study

Use a clean checkout of `91573b356c8e85b09de311e7be09503cfc7219c8`, the
locked release binary and Rust 1.101.0. This run used Python 3.12.3 on
x86-64 Linux under WSL2. Windows shared the physical host. One worker
slot serialized the work. An attempted Windows slot acquisition during
WSL measurement was refused. No second hardware group was available.

```sh
python3 -m lab.slot
python3 -m lab.search --root runs/series init series --interval 2
python3 -m lab.search --root runs/series run
```

The check preset first ran four rounds and all six controls without a
failure. For the series a test parent killed its own child during the
first reserved LRU control. The child exited with signal 9. A new
`run` charged 15 seconds and the full reservation, then restarted the
control under a new attempt. The two-second inter-round delay required
no interaction. A later `pause` drained attempt 247. The journal then
held 246 accepted jobs, one interruption and 298.22 occupied seconds.
After a separate browser test, `resume` continued at 248. This tests
process recovery and durable state. No physical reboot was performed.

The current reporting code can read the original journal. For a full
artifact check, run `python3 -m lab.search --root runs/series verify`
from a checkout with that command, pointing to the original private directory.
The measured revision charged reader lanes. Later accounting adds a
helper lane to new reservations. No old costs or timings were rewritten.
A rerun of the same inputs is replication. Choose a new reserved set
before tuning against these observations.

## Search on simulated source bytes

Both arms had six rounds and 120 screening seconds each. Each candidate
ran twice and had to agree byte for byte. Simulate all twelve development
schedules at 16 and 32 MiB and check the reverse-16 replay. Higher scores
are better. The mean is over 24 cells. The worst includes both replays.
Q2 means a probation target of **2/16**, compared with the Resident 2Q
control's 4/16. W16T4 means a 16-block trailing bitmap and a four-vote
threshold.

| Round | Fixed | Score | Adaptive | Score | Adaptive selection |
|---:|---|---:|---|---:|---|
| 1 | W16T4 | -44.31 | W16T4 | -44.31 | Shared anchor |
| 2 | Q8 | -53.48 | Q8 | -53.48 | Shared anchor |
| 3 | W8T4 | -45.76 | W8T4 | -45.76 | Explore |
| 4 | Q2 | -36.94 | W16T8 | -45.48 | Refine W16T4 |
| 5 | W32T16 | -44.68 | W16T12 | -45.98 | Refine W16T4 |
| 6 | Q12 | -147.79 | Q2 | -36.94 | Explore |

The fixed arm found Q2 after 1.315 s. Adaptive needed 1.991 s and found it
during exploration. The first anchor gained 7.45% on average but lost
103.51% in its worst case. Q2 gained 15.67% on average with a worst loss
of 105.23%. The LRU control scored -0.01, CLOCK -36.60, exact -48.42,
Window-32 -44.95, Resident 2Q -40.70 and direct -643.38. The best **new**
setting still lost to a simple baseline under this score.

| Arm | Total screening s | Gain vs first anchor | Gain per occupied hour |
|---|---:|---:|---:|
| Fixed | 2.069 | +7.37 points | +12,819 points |
| Adaptive | 1.991 | +7.37 points | +13,319 points |

The normalized adaptive rate was numerically higher. Its denominator
was just 78 ms shorter. These two-second screens provide no reliable
evidence of higher productivity. Fixed reached the same best score
earlier. Both arms paid for their own screens. The identical frozen
choice shared downstream validation. Neither arm earned any confirmed
replacement per worker-hour.

Capacity changed the interpretation. At 16 MiB Q2 saved 30.92% on both
mixed and repeat. At 32 MiB it saved 19.82% on mixed but requested
348,151,808 simulated bytes on repeat against 169,639,936 for LRU.
The repeat range stayed at 2,048 pages. Giving the policy more space
helped it, yet LRU benefited much more. Treat a useful recurring range
and alternating ranges as distinct cases in the next search.

At 16 MiB only 2,019 slots fit. Neither LRU nor Q2 hits B on repeat.
At 32 MiB LRU hits B **30,720** times. Q2 hits B **zero** times,
despite reducing A misses from 18,660 to 9,731. Q8's half-capacity
probation threshold is 2,027 slots, just below the repeated range.
It also records zero B hits. Q12 recovers 16,384 B hits but increases
A misses to 30,033. A static split alone did not protect both streams.

## Buffered file results

The table gives equal-weight means and worst signed changes across
the 24 primary development cells. It describes the matrix. Independent
checks and depth 4 are excluded. The paired decision uses each cell.

| Variant | File bytes mean / worst | A throughput mean / worst | A p99 mean / worst |
|---|---:|---:|---:|
| Q2 | +4.88% / -105.48% | +10.68% / -42.24% | +7.62% / -11.23% |
| Short LRU | -0.001% / -0.015% | +4.44% / -2.37% | +2.37% / -8.33% |

Q2 saved 19.82% and 19.80% on mixed at depths 1 and 16. At depth 16
median file traffic went from 414.40 to 332.35 MiB. On repeat, file
traffic regressed by 105.23% and 105.48%. The depth 1 rate loss of
42.24% cleared the noise band. On **alternate**, depth 1 instead gave
+19.82% bytes, +21.63% A rate and +5.42% A p99. Treating every
second scan as useful reuse would miss this difference.

Short LRU on mixed depth 16 recorded 415,375 vs 455,550 A requests/s
and 273.12 vs 270.77 microseconds A p99. Median paired changes were
+10.49% and -0.30%. A/A bands of 9.14% and 16.06% were too wide
for the 5% guardrail. Even at depth 1 the mixed p99 band was 6.14%.
The largest engine p99 decline, -8.33% on shift-after at depth 16,
was also unresolved. The joint target requires both measures to pass.

## What changed under the lock

The short path retires a flight with no waiting readers by clearing its
key. It avoids constructing an unused published result and replacing
the page-sized record. It still fills the same arena, notifies waiters
and returns a page to the caller. Shared flights retain the full path.
At the 32 MiB cap all cached paths reserved 33,549,303 bytes including
the reader, indices, history and sixteen flight buffers, with 4,055
usable slots. No new retained page exists outside that budget.

Five paired observer checks per path and depth on development mixed
gave these medians. Hold and wait are sums across operations and
threads in the measured phase. They can exceed elapsed time. The
last columns compare instrumented to plain A throughput on each path.

| Depth | LRU hold ms | Short hold ms | LRU wait ms | Short wait ms | LRU probe cost | Short probe cost |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 71.02 | 64.74 | 4.29 | 4.62 | -11.11% | -11.94% |
| 4 | 72.76 | 62.13 | 230.80 | 195.18 | -24.52% | -27.33% |
| 16 | 125.21 | 118.11 | 3,689.27 | 3,496.53 | -36.68% | -36.75% |

At depth 16 probes counted 132,802 vs 132,800 logical page copies and
96 vs 73 wakes. The counter sees cache and flight traffic. It cannot
establish which temporary copies an optimizing compiler emitted.
A smaller observed hold total does not isolate a cause of tail latency.
The observer also increases peak process memory. Keep diagnostics
separate. No evidence here warrants sharding or changing page ownership.

Direct buffered reads changed A throughput by -52.05% at depth 1,
-31.02% at depth 4 and +155.04% at depth 16 on development mixed.
At depth 16 the medians were 398,884 and 1,004,776 A requests/s.
The direct path requested 150.52% more file bytes. A warm OS cache
and bypassing shared state are plausible explanations. The noisy
comparisons cannot establish a stable speedup or assign causality.
No physical device or SQL benefit follows from these numbers.

## Independent checks and decision

Selection was frozen before the file runs. The two fresh input sets were
never passed to either selector. The 4b seed 101 remained excluded.

| Reserved workload | Depth | Q2 bytes | Q2 A rate / p99 | Short LRU A rate / p99 |
|---|---:|---:|---:|---:|
| mixed | 1 | +19.998869% | +25.97% / +12.29% | +3.37% / +3.29% |
| mixed | 16 | +19.981523% | +12.32% / +14.28% | +7.29% / +9.20% |
| order-32 | 1 | +20.221565% | +24.92% / +15.73% | +1.95% / -2.43% |
| order-32 | 16 | +20.202782% | +8.99% / +10.50% | +8.46% / +11.30% |

The byte reduction on new mixed is real but below 20% at both depths.
All timing changes in this table are inconclusive. The short path's
mixed throughput median also falls short of +10% at depth 16. Of 28
primary cells including reserved inputs, Q2 passed six and short LRU
passed none. At least one key metric was unresolved in 22 and 28 cells
respectively. Rejection means the evidence failed to qualify a change.
It does not prove that the engine variant is slower.

The descriptive Pareto view is useful for spotting trade-offs. On
development mixed at depth 16, Q2 and direct both survive on absolute
medians. Q2 spends fewer bytes. Direct uses 1.53 CPU seconds and
10.48 MiB peak RSS against Q2's 1.67 seconds and 42.85 MiB. Short LRU
is dominated in that cell. Ranks near measurement noise can flip.
Do not optimize the size of the frontier.

## Accounting and next test

The journal records **894 attempts**, one deliberate interruption and
893 verified jobs. Six controls, twelve arm screens, three snapshots
and 29 full-answer preflights preceded or supported **843 complete
pairs**. These include 87 calibrations, 233 A/A pairs, 493 comparisons
and 30 observer pairs. LRU was the lower-byte reference in every cell.
Seven cells stopped at five regular pairs per contrast, 22 extended to
nine. The slowest observed B scan took 1.269 s against the 10 s limit.
Replay checked complete counters, matched serial development reads to
simulation, reconciled both members of every pair and recomputed
diagnostic totals from the retained order logs.

The series charged 1,150.52 worker seconds, 8,561.62 reader-lane
seconds, 104.11 MiB peak sampled worker RSS and 1,983.91 MiB of
artifact reservations and files before journal overhead. Adding the
later helper allowance retrospectively would still fit the 60,000
lane-second cap. Time limits are ceilings. Neither a full overnight
soak nor an independent second machine is claimed.

Next, hold LRU fixed and measure how A/A bands change with longer
members. Then test a small bounded history for recently evicted pages
near the capacity boundary. Keep alternate and both shifts as controls,
charge the history to the same budget and reserve new inputs.
