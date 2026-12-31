# 7b.2 · CPU placement and stock stability

[Decision](../docs/decisions/0016-range-observer.md) ·
[Prior measurements](observer-memory.md#do-the-first-eight-scans-explain-the-drift)

## Registration before capture

Hypothesis: placing the backend and I/O workers on separate virtual
CPUs reduces drift in repeated stock queries. In earlier 24 KiB
controls the faster member of a noisy pair made fewer voluntary
switches. A scheduler intervention can change the work itself. Do
not pool timings across placements or treat a switch as a wakeup.

Use the [stock SQL protocol](observer-memory.md#supervised-controls-before-capture)
on the dedicated four-vCPU guest. Keep the same pinned packet, one
million rows, 16 MiB shared buffers, one client and one outstanding
request. Evict before every timed scan. Require zero shared heap hits,
4,425 reads and the exact sum. Compare 24 and 128 KiB. At each width
run six A/A pairs per placement, alternating placement order between
rounds. Run 24 KiB then 128 KiB within each placement. Start a fresh
server per member. Preserve all 32 calls and five scheduler boundaries.
Use the normal guest mask 0–3 for free placement. For split placement
pin the postmaster and its I/O workers to CPU 3 and the query backend
to CPU 2 before warmup. Verify each mask at each boundary, including
new workers. No host affinity change, privileged container or new
network listener. This separates these processes within the guest.
It cannot reserve physical cores or prevent other tasks using them.

Primary diagnostic per width: all six split A/A pairs within 5% of
the first member and a lower median absolute drift than free placement.
For each placement and width count pairs where the slower member also
made more backend voluntary switches. Predict at least five at free
24 KiB. Count involuntary switches separately, report ties and retain
scans 1–8 and 9–32 separately without reclassifying the full block.
Use the same 144 physical host receipts, dynamic worker fences and
independent ARM64 recount. One capture up to 900 seconds and 128 MiB
plus the same-boot reference, two CPUs and 2 GiB. Retain every failure.
Allow one full new capture only for an externally interrupted attempt.

Regardless of the diagnostic, test the preselected split mask in the
[original stock matrix](observer-widths.md#independent-guest-control).
Keep the four cells, cold and stream, full 32 scans, 3 pairs per
profile and cell, dynamic worker accounting, 5% maximum in **all 24**
pairs, stock binary, resources, coverage, admission and recount rules.
Run the million-row and grouped untimed prerequisite on the same boot.
One matrix, one replacement only on external interruption. No retry
to obtain a favorable result. Keep 7c closed on any failed gate.

## Bounded mapped observer before capture

Independently of stock timing, test a second fixed-width observer
on the same pinned PostgreSQL 19.0 source. Build with `--mapped`
instead of `--binary` in the [build procedure](observer-binary.md#reproduce).
Keep both existing formats unchanged. Require the exact stock executable,
checksummed observed executable and marker, original fault handling and
an isolated cluster per cell. Use the same million-row qualification
as the original matrix with 16 MiB shared buffers, both methods and
both limits. No candidate timing. Limit each cell to 512 MiB RAM,
two CPUs, 900 seconds, and 128 MiB of output. Run one full correctness
study on the controller, retain errors and fix implementation defects
in fresh roots. Use a separate ARM64 replay.

The hypothesis is that reserving fixed slots removes one write syscall
per event while preserving coverage. A2 reserves a 64-byte slot with
a shared 32-bit counter, writes the A1 fields with the new tag, then
publishes the one-based ticket in the last word. A fresh 32 MiB file
per restart bounds each stream at 524,288 slots. Phase boundaries use
the same allocator and an M2 record with a zero-padded phase name at
offset 4. A process may finish out of order. Replay reservation order
only after shutdown. Do not equate this with A1 append order, a
durable log or a live consumer protocol.

Reject overflow, incomplete slots, changed tags, misplaced tickets,
unmatched completions, phase errors, partial coverage and failed
fault controls. Require the independent per-scan histogram recount,
frozen page replay and matching offline reports. Mapping, contention
and page faults can cost more than appending. Only a separate gated
study may test the overhead hypothesis.

## Larger SQL workload before capture

Double the heap to 2,000,000 rows, 8,850 pages and sum
14,000,007,000,000. Keep one client, the pinned stock server and
128 KiB limit. Compare 128 with 512 MiB of shared buffers, using
the split mask above. The original 128 KiB split control was stable
at 16 MiB. Test new budgets and work separately.

* Evict before every call. Predict less than 5% absolute median
  change when both have exactly 8,850 reads. No claim of equivalence.
* Retain pages after warmup. Predict at least 75% of pages read on
  every 128 MiB call and only hits at 512 MiB. Require two identical
  untimed profiles in opposite orders and match each timed query to
  the corresponding profile. Predict at least 5% median improvement
  and five positive pairs out of six at 512 MiB.

Use the same [paired SQL protocol](observer-memory.md#fixed-read-limit-before-capture),
including every 5% identical-setting control, 32 calls, host checks,
2 GiB and two CPUs. Alternate cold and retained pairs. Require each
profile to pass all six A/A controls independently. Use a controller
compatibility check, then one guest capture (900 seconds plus fresh
reference), two guest replays and independent ARM64 verification.
Allow one full new capture for external interruption only. Keep the
two-million-row study separate from stock observer qualification.

## Placement result

The stock capture at `bde9a1a` retained 1,536 responses with
144 clear receipts, 1,048 host samples and a maximum gap of 283 ms.
All 240 boundaries matched. No worker births or throttles were
recorded. ARM64 reproduced both guest reports and the independent
recount rejected alterations to the decision, transcript, scheduler
counters, settings and client timing.

**The split placement criterion passed at 128 KiB only.** At
24 KiB the slower backend made more voluntary switches in every
pair in both placements. Splitting the tasks did not eliminate that
association. At 128 KiB the association weakened from five pairs
to two. These measurements do not identify a causal cost per switch.
The 24-pair stock qualification remains a separate decision.

Each row contains six A/A pairs. The percentage is median absolute
drift. The next columns count pairs above 5%, pairs with more
voluntary switches in the slower member and pairs with more
involuntary switches in that member. Parentheses give ties.
Only 1–32 determines the diagnostic outcome.

| KiB | Mask | Scans | Median | Over 5% | Voluntary | Involuntary |
|---:|---|---|---:|---:|---:|---:|
| 24 | free | 1–32 | 18.88% | 5 | 6 (0) | 4 (0) |
| 24 | free | 1–8 | 12.87% | 5 | 6 (0) | 0 (1) |
| 24 | free | 9–32 | 21.00% | 6 | 6 (0) | 3 (1) |
| 24 | split | 1–32 | 11.05% | 5 | 6 (0) | 3 (0) |
| 24 | split | 1–8 | 9.94% | 5 | 6 (0) | 3 (2) |
| 24 | split | 9–32 | 9.75% | 3 | 5 (0) | 3 (0) |
| 128 | free | 1–32 | 7.00% | 4 | 5 (0) | 0 (0) |
| 128 | free | 1–8 | 5.72% | 3 | 5 (0) | 1 (0) |
| 128 | free | 9–32 | 2.96% | 2 | 5 (0) | 2 (0) |
| 128 | split | 1–32 | 1.19% | 0 | 2 (0) | 2 (0) |
| 128 | split | 1–8 | 1.61% | 0 | 2 (0) | 3 (2) |
| 128 | split | 9–32 | 0.83% | 0 | 1 (0) | 2 (1) |

Mean client ms per SELECT in the first and second 32-query blocks
and signed drift. Positive drift means a slower second execution.

| Pair | Free 24 KiB | Split 24 KiB | Free 128 KiB | Split 128 KiB |
|---|---|---|---|---|
| 1 | 89.228 → 96.438 (+8.08%) | 76.496 → 81.404 (+6.42%) | 119.960 → 121.337 (+1.15%) | 119.728 → 121.231 (+1.26%) |
| 2 | 91.880 → 75.287 (−18.06%) | 69.603 → 81.166 (+16.61%) | 120.456 → 117.733 (−2.26%) | 121.078 → 121.789 (+0.59%) |
| 3 | 73.767 → 88.293 (+19.69%) | 78.651 → 80.526 (+2.38%) | 113.609 → 106.730 (−6.06%) | 119.686 → 121.071 (+1.16%) |
| 4 | 109.730 → 81.939 (−25.33%) | 94.823 → 79.947 (−15.69%) | 113.655 → 122.683 (+7.94%) | 123.465 → 119.946 (−2.85%) |
| 5 | 101.506 → 79.748 (−21.44%) | 71.403 → 105.875 (+48.28%) | 121.298 → 108.039 (−10.93%) | 120.723 → 119.656 (−0.88%) |
| 6 | 88.971 → 85.488 (−3.91%) | 79.595 → 75.588 (−5.03%) | 120.822 → 109.124 (−9.68%) | 119.491 → 120.942 (+1.21%) |

Reproduce using the [supervised recipe](observer-memory.md#reproduce)
with study `placement` and the same `lab.memory_probe` reference.
The report SHA-256 including LF was
`9e2ca19316e608f225d2c39728dbdb9eda5d6dc2bbd64fc4762e278820ee7046`.

## Mapped correctness result

All four cells passed at `0760a00` with packet built at `6eff82b`.
All 1,568,294 events reconciled with 784,142 request pairs and ten
fault markers. These counts exclude the M2 phase slots. The warm
control hit all 4,425 heap pages without read events. Both wide
cells retried a short read. All four cells recovered from error and
cancellation. This is coverage evidence. The cost gate remains separate.

| Method | KiB | Records | Requests | Replayed pages | Cold completions in another process |
|---|---:|---:|---:|---:|---:|
| sync | 8 | 592,476 | 296,237 | 296,220 | 0 / 4,425 |
| sync | 128 | 191,671 | 95,834 | 305,072 | 0 / 280 |
| worker | 8 | 592,476 | 296,237 | 296,220 | 4,412 / 4,425 |
| worker | 128 | 191,671 | 95,834 | 305,072 | 280 / 280 |

The independent histogram reader counted 710,294 operations and
1,065,216 pages across the 256 main scans. Those totals exclude
planning, warmup, final answers and separate fault exercises.
Two offline controller replays matched capture. The first verification
launcher on ARM64 had a malformed environment assignment. The next
comparison stopped at Windows CRLF versus Unix LF. Replaying the same
archive with an explicit check for that one final carriage return
matched every other byte, including the independent counts. The
SHA-256 of the LF-terminated report is
`d325845c4a6a105f76230ffded1aafc5cc2f10a409cec57ed8a3773c9b200ca9`.

Use the existing A1 journal as the prior. Build both the frozen
example and the A2 packet first. Only the first exposure command
runs the isolated disposable container study.

```sh
cargo build --locked --release --example frozen
python3 -m lab.exposure mapped runs/mapped runs/capture --run runs/build/mapped.tar > runs/captured.json
python3 -m lab.exposure mapped runs/mapped runs/capture > runs/replayed.json
cmp runs/captured.json runs/replayed.json
python3 bench/observer/check_widths.py runs/mapped runs/captured.json
```

## Split stock result

At `93e64b6` all **24 of 24** stock pairs passed the original 5%
test. The maximum absolute change was 4.136% in the worker stream
at 8 KiB. The earlier failed series remain separate. This qualifies
the [A2 cost test](observer-cost.md) under the same split placement.
It establishes neither a physical core reservation nor the cost of
tracing.

Each entry gives both sums of 32 executor times in ms and absolute
drift as a percentage of the first sum. The window includes scans
1–8. Forced eviction is labeled cold. Stream keeps shared buffers.

| Method | KiB | Profile | Pair 1 | Pair 2 | Pair 3 |
|---|---:|---|---|---|---|
| sync | 8 | stream | 1585.189 → 1616.747 (1.99%) | 1596.084 → 1564.325 (1.99%) | 1607.116 → 1592.670 (0.90%) |
| sync | 8 | cold | 1655.122 → 1669.405 (0.86%) | 1642.596 → 1653.337 (0.65%) | 1635.932 → 1679.677 (2.67%) |
| sync | 128 | stream | 1454.633 → 1430.776 (1.64%) | 1414.939 → 1472.026 (4.03%) | 1417.503 → 1413.943 (0.25%) |
| sync | 128 | cold | 1504.954 → 1470.317 (2.30%) | 1453.044 → 1442.720 (0.71%) | 1445.968 → 1454.560 (0.59%) |
| worker | 8 | stream | 2313.995 → 2228.739 (3.68%) | 2367.428 → 2269.508 (4.14%) | 2230.973 → 2256.793 (1.16%) |
| worker | 8 | cold | 2392.690 → 2485.386 (3.87%) | 2488.850 → 2485.307 (0.14%) | 2447.428 → 2463.770 (0.67%) |
| worker | 128 | stream | 3536.581 → 3561.909 (0.72%) | 3546.548 → 3535.043 (0.32%) | 3770.174 → 3644.898 (3.32%) |
| worker | 128 | cold | 3885.376 → 3897.124 (0.30%) | 3860.535 → 3919.039 (1.52%) | 3907.973 → 3842.957 (1.66%) |

The 1,536 scans matched the preregistered read profiles. Both new
workers appeared in one pair. All 240 boundaries reconciled. The
144 receipts covered 783 samples with a maximum gap of 280 ms.
Two guest replays matched capture. ARM64 reproduced the width,
preliminary and control reports and the independent recount with
per-pair details. LF-terminated SHA-256 values are
`a1c17eb9618393eaad331900f55610a0c38c103b9644efe84884f05826273ad4`
for the stock report and
`023c1ec0f67c8b21d3f1527943d3918f1b09c680b318035331964bf1a64499ee`
for the recount.

## Two million rows

At `90445d4` all six retained comparisons favored 512 MiB. The
median reduction in client time was **15.56%** with an inclusive
interquartile range of 14.95% to 15.92%. All six retained controls
passed. At 128 MiB reads fell by 48 pages per call from 8,802 to
7,314. At 512 MiB every measured call hit all 8,850 pages. This
result applies to the prepared aggregate on stock PostgreSQL and
its shared buffers. It does not estimate an AndarDB cache benefit
or count physical disk reads.

Evicting before each call restored 8,850 reads. The median reduction
was −1.41%. The second control failed, leaving the cold comparison
inconclusive. Each row shows mean ms per SELECT at 128 and 512 MiB,
the reduction at 512 MiB, and the signed drift of the matching
identical-setting control. Positive control drift means slower second.

| Round | Control MiB | Retained 128 → 512 | Control | Evicted 128 → 512 | Control |
|---:|---:|---|---:|---|---:|
| 1 | 128 | 70.982 → 59.703 (+15.89%) | +1.37% | 72.594 → 73.669 (-1.48%) | +0.62% |
| 2 | 512 | 73.092 → 59.901 (+18.05%) | +0.30% | 72.205 → 73.133 (-1.29%) | -43.65% |
| 3 | 128 | 71.994 → 61.294 (+14.86%) | +2.00% | 72.272 → 80.133 (-10.88%) | -0.94% |
| 4 | 512 | 70.718 → 61.298 (+13.32%) | -3.86% | 72.275 → 73.243 (-1.34%) | +0.85% |
| 5 | 128 | 71.071 → 60.248 (+15.23%) | +4.25% | 71.157 → 72.481 (-1.86%) | +0.24% |
| 6 | 512 | 71.746 → 60.313 (+15.94%) | +0.58% | 73.674 → 73.774 (-0.14%) | +1.58% |

The failed 512 MiB control averaged 130.732 then 73.672 ms.
In a descriptive follow-up scans 1–8 took 2,458.550 then 643.761 ms,
accounting for 96% of the full difference. During those groups the
I/O workers used about 2,135 then 326 ms of CPU and the backend made
3,402 then 326 voluntary switches. Later groups each took under 583 ms.
Keep this early excursion. It does not explain the separate
[late drift](observer-memory.md#do-the-first-eight-scans-explain-the-drift)
or establish a cause.

All 144 receipts were clear across 795 samples with a maximum gap of
299 ms. There were no recorded worker births or throttles. Two guest
evaluations, ARM64 and controller replays agreed on all 1,536 calls.
The independent checks matched and rejected changed answers to the
qualification question, logs, counters, settings and durations.
Use the [supervised recipe](observer-memory.md#reproduce) with
`lab.memory_trials large` and `lab.retention --large` for the
reference. LF-terminated report SHA-256:
`b2cfbc86782fdda6adcf06ced9290ae7345917a6dbdfccdf0813bddd4b46180f`.
