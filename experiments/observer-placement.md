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
