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
