# 7b.2 · Shared memory and SQL response

## Question and limits

The [fixed-width intervention](observer-waits.md#fixed-width-intervention-result)
found higher scheduled CPU when submission was delayed at 24 KiB but
little change at 128 KiB. The [connection control](observer-waits.md#connection-limit-result)
suggests that the transition depended on the buffer allowance. Test
that mechanism at larger budgets, then measure SQL separately. This
is a single-client PostgreSQL 19.0 study. No forwarding, production
settings, general policy ranking or software promotion. Keep the
[stock stability and observer cost gates](../docs/decisions/0016-range-observer.md).

Reuse the private, hash-checked switch packet built at `43419be`.
Use the frozen million-row heap (4,425 pages, sum 3,500,003,500,000),
100 allowed connections, no parallel query or autovacuum, worker I/O,
one request in flight and one prepared aggregate. All requests use
an isolated local Unix socket. No external data or network. Eviction
clears the PostgreSQL heap buffers only. No device cache claims.

## Before the memory sweep

On the controller run one unscored development sweep at 16, 32, 64,
128, 256 and 1,024 MiB. Compare 24 and 128 KiB in stock PostgreSQL
and the calibrated normal and deferred diagnostics. Run the entire
order and its reverse. Use a fresh server per member, one excluded
warmup and eight evicted scans. Check the answer and actual plans,
require full contiguous diagnostic coverage and match counts to stock.
Before any timing require combined reads in every measured wide
reference scan. At 64 MiB and above also prewarm the heap and require
a fully resident scan with no heap reads. Allow a 2 GiB two-CPU
container for 900 seconds, at most 64 MiB output, plus calibration.
Keep every failure. No CPU or latency evidence from this sweep.

Expect the maximum at 128 KiB to grow from three pages at 16 MiB
to sixteen by 64 MiB. Predict over 90% early issuance at 24 KiB,
under 10% early at 128 KiB with 16 MiB, and over 90% at 128 KiB
with 64 MiB or more. Check if deferring at fixed 128 KiB increases
the wait share by at least 40 percentage points at each larger
budget in both orders. Report any change of ranges separately.

## Supervised controls before capture

Use the same frozen heap, packet, connection ceiling and 16 and
128 MiB shared buffers. A fresh standalone cluster per study runs
on one idle guest with two CPUs and a 2 GiB container limit. A new
server and a single local psql connection per member, one excluded
warmup and 32 scans as above. Default to no explicit pause between
queries. No arrivals during service, depth one only. Use eight-scan
groups with the existing task fences and dynamic worker accounting.
Require 144 host receipts, three per member as in the
[guarded study](observer-activity.md#host-evidence). Never time the
diagnostic server. Never promote this single-client control to a
workload ranking. Preserve refused runs. No retries of individual
members. Budget one guest capture per question, 900 seconds and
128 MiB output each plus a fresh same-boot reference and offline
verification. Exercise a separate unscored controller smoke for
compatibility before each capture. Fix implementation failures in
a new revision and keep the original attempt.

1. **Mechanism.** At each memory budget and each of 24 and 128 KiB
   compare six normal/deferred pairs in alternating order. Require
   unchanged ranges in every pair. At 128 MiB expect deferral to
   reduce early submission and increase wait and signal shares by
   at least 40 percentage points each, and raise combined scheduled
   CPU by at least 5%, together in five of six pairs at each width.
   Expect the same at 16 MiB and 24 KiB. At 16 MiB and 128 KiB
   expect absolute median changes below 10 points in wait and signal
   shares and below 10% CPU. Report groups 1–8 and 9–32 separately.
2. **Stock SQL.** Compare unmodified PostgreSQL settings only.
   At each budget run six identical-setting A/A pairs alternating
   24 and 128 KiB. Then run six paired stock comparisons at each
   budget with 24 KiB as reference, alternating member order.
   No candidate server timing. The second half is a diagnostic
   even if the first half fails. Require every A/A block total to
   agree within 5% of the first member for a timing claim at that
   budget. Report all results, including the worst control. The
   earlier stock qualification and 7c hold remain independent.
   Use actual prepared SELECT response times from psql on the local
   Unix socket. Exclude eviction, statistics reads and process
   snapshots. Verify 4,425 heap reads and zero hits per measured
   query from relation statistics. Check stock EXPLAIN IO separately
   before timing against the reference. Primary improvement is
   100 × (24 KiB total − 128 KiB total) / 24 KiB total. Expect at
   least 5% median improvement and five positive pairs at 128 MiB.
   Expect a negative median at 16 MiB. Show each delta, absolute
   per-query means, median and inclusive quartiles. No tail or app
   performance claims. Secondary CPU totals include supporting SQL
   in both members. No subtraction for that work.

Use fresh nonces per pair and a clean pinned checkout. Retain the
raw plans, timings, group boundaries and host transcript. Require
two matching guest replays, an independent recount and ARM64 replay.
Neither a change in requests per scan nor a difference in CPU time
alone qualifies as an improvement in SQL response.

## Sweep result

The sweep at `c54431e` retained 576 evicted scans and 48 fully
resident controls. The latter read no heap pages into shared buffers.
All evicted scans read all 4,425 pages. Both orders and both diagnostic
modes had identical ordered ranges at each setting, and request
counts matched stock. The first three numeric columns below describe
the diagnostic with the 128 KiB limit. Early means that the reader
still held earlier buffers at submission. Shares pool 16 scans at
each setting. The last two columns are stock wait decisions.

| Shared MiB | Largest read in pages | Requests | Early | Waits at 24 KiB | Waits at 128 KiB |
|---:|---:|---:|---:|---:|---:|
| 16 | 3 | 1,476 | 0.07% | 41.68% | 96.33% |
| 32 | 15 | 298 | 0.34% | 49.83% | 99.10% |
| 64 | 16 | 280 | 98.19% | 53.27% | 2.08% |
| 128 | 16 | 280 | 98.21% | 50.81% | 1.85% |
| 256 | 16 | 280 | 98.21% | 88.95% | 5.38% |
| 1,024 | 16 | 280 | 98.19% | 86.55% | 9.22% |

The mechanism changed between 32 and 64 MiB. At 128 KiB, deferring
submission raised the wait share by less than one point at 16 and
32 MiB. At 64 MiB and above it raised the share by at least 88
points in both orders. At 24 KiB, at least 99.8% of requests were
early in each pooled setting but stock wait shares still varied.
The calibration shows why a wait decision need not imply a sleep.
More memory alone did not guarantee fewer waits.

ARM64 replay matched canonical JSON
`2990ea1478c1e4194474b82726fbf0b7c024f97e18b6d2974eda19709083b8e8`.
The first guest launcher at `9ac7e89` failed before the first receipt
because the entry point lacked the slot import. Preserve the failed
launch. Both entry points now have a regression test.

## Reproduce

Use the [private build](observer-waits.md#wait-path-diagnostic) with
the same toolchain. Verify the pinned binary hashes in the packet.
Use a fresh private root per study. Keep the Git tree clean and
the isolated container image local. Never run the packet on the host.

```sh
python3 -m lab.memory_probe runs/ladder --run runs/demand-build/waits.tar > runs/ladder.json
python3 -m lab.memory_probe runs/ladder > runs/review-ladder.json
cmp runs/ladder.json runs/review-ladder.json
```

For each of `sql` and `cpu`, reserve stdout and stdin for the
[existing host supervisor](observer-activity.md#capture-and-replay).
The following examples use `sql`. The capture command only works
over that channel. It verifies a fresh reference on the same guest
before issuing receipts. Copy the full external transcript back
as `runs/host.log`, then run the remaining commands offline.

```sh
python3 -m lab.memory_trials sql runs/trial --run runs/demand-build/waits.tar
python3 -m lab.memory_probe runs/trial/reference > runs/ref.json
python3 -m lab.memory_trials sql runs/trial --host-log runs/host.log > runs/review-a.json
python3 -m lab.memory_trials sql runs/trial --host-log runs/host.log > runs/review-b.json
cmp runs/review-a.json runs/review-b.json
python3 -m bench.observer.check_memory runs/trial runs/review-a.json runs/ref.json runs/host.log > runs/check.json
```

Require equality with the capture's `pending.json` after removing
the final newline. Replay the raw archive on ARM64 using the same
data readers and compare all files. Reject missing or reordered
receipts, changed settings, clocks, answers, counts or ranges and
inconsistent decisions. The independent reader uses the verified
reference, raw plans and snapshots. No report contains authentication
material. Keep the journals, process evidence and reports private.

## Retained-buffer question before capture

The forced eviction control isolates PostgreSQL reads. Applications
also issue consecutive queries without clearing the database cache.
First determine whether they still do comparable work. Keep the
same million rows, one client, stock server, packet and connection
ceiling. Start fresh at 16, 128 and 256 MiB with each read limit,
in forward and reverse order. Evict before the one excluded warmup,
then let the next 32 prepared SELECTs run without eviction, process
snapshots or timings. Require exact answers and 4,425 total heap
hits plus reads per query. Hypothesis: the 16 MiB control retains
at least 75% read exposure, 256 MiB becomes fully resident and
128 MiB lies near a transition. Require the exact 32-scan page
profiles to match in both orders and at both limits before using
a given size for a stock timing comparison. Keep mismatches.
Use one controller container, two CPUs, 2 GiB and 900 seconds.

### Independent capture after competing work

The first stock SQL attempt at `bf94791` was interrupted by a busy
host on receipt 141 of 144. A runner was active on inspection.
The supervisor stopped the run. Retain the archive as rejected.
No inspection of partial timings, pair reuse or pooling. Before
evaluating any timing results, allow one independent stock capture
with the same frozen revision, schedule and limits on a new guest
boot. If the CPU run also encounters competing work, apply the
same limit of one independent full capture after the interruption.
Never repeat a completed series for unfavorable noise or effects.

### Retained exposure result and stock memory comparison

The controller at `0565a7a` retained all 384 responses and ARM64
reproduced the digest
`16fbd7dd918c688793b31fbdf2f7b4924ad46a439adb049094815c0005fe2dc0`.
Use `python3 -m lab.retention runs/retained --run runs/demand-build/waits.tar`
and omit the packet on replay.

* At 16 MiB the two widths and two orders read 4,393 pages in
  the first retained scan and 3,401 in the last, losing 32 per scan.
* At 128 MiB reads fell from 4,390 to 3,305 at 24 KiB and from
  4,377 to 2,889 at 128 KiB. Exclude this budget from matched
  retained timing. Keep its forced eviction control separate.
* At 256 MiB all 32 retained scans were shared hits in every member.

**Before timing:** compare stock SQL at 16 versus 256 MiB with
the same read limit. The intentional difference is cache residency.
Hold query, row count, answer, container limit and client schedule
fixed. Reproduce the exact retained profile on the guest first and
require each timed query to match that budget's reference. An idle
worker set is acceptable only for a verified all-hit member.
Use the same host gates, timing rules, budgets and paired orders as
the forced eviction SQL study. Replace the first twelve pairs with
six A/A controls at each read limit alternating memory sizes. Then
use six 16 versus 256 MiB pairs per limit, alternating order. Require
all six controls at a limit within 5% for a qualified result at that
limit. Predict at least 5% median improvement and five positive
pairs per limit at 256 MiB. No pooling with the cold series. Preserve
any failed launch. Allow one independent full run after a host
interruption only. A shared hit still entails a full scan and sum.

## Evicted SQL result

The fresh stock run at `bf94791` retained all 1,536 responses.
There were 144 clear receipts, 854 host samples, a 279 ms maximum gap,
240 scheduler boundaries, no new workers and no recorded throttles.
The ARM64 checker at `b11a4bb` matched both guest replays, reference,
host log and summary. It rejected changes to the decision, transcript,
scheduler counters, settings and client times.

**Neither budget passed the 5% noise gate.** Both directions held
in every pair, but identical stock executions at 24 KiB disagreed.
Five of six 24 KiB controls failed. All six 128 KiB controls passed.
The differences below describe these runs only. Retain the full
series and do not rerun it in search of a pass.

| MiB | A/A drift, % in order, alternating 24 and 128 KiB | Median saving | Interquartile range |
|---:|---|---:|---:|
| 16 | −27.04, −0.17, −10.10, −0.69, −24.04, +1.82 | −52.64% | −69.25 to −47.39% |
| 128 | −26.58, +1.19, +0.05, +0.83, −17.60, +3.23 | +47.84% | +47.33 to +50.12% |

Client ms per query, mean of 32 calls in each member. Positive saving
means faster at 128 KiB. Odd pairs ran 24 KiB first.

| Pair | 16 MiB · 24 → 128 KiB | Saving | 128 MiB · 24 → 128 KiB | Saving |
|---:|---:|---:|---:|---:|
| 1 | 68.038 → 122.148 | −79.53% | 71.066 → 37.403 | +47.37% |
| 2 | 79.632 → 116.943 | −46.85% | 70.462 → 37.246 | +47.14% |
| 3 | 70.677 → 122.674 | −73.57% | 69.668 → 36.701 | +47.32% |
| 4 | 79.179 → 117.963 | −48.98% | 73.298 → 37.891 | +48.31% |
| 5 | 77.440 → 121.042 | −56.31% | 74.834 → 36.879 | +50.72% |
| 6 | 78.698 → 113.146 | −43.77% | 84.456 → 37.453 | +55.65% |

In each failed A/A pair the second backend had fewer voluntary
switches. For example, the first 16 MiB control recorded 18,235
versus 6,172 switches and 94.875 versus 69.219 ms per query.
This does not isolate a cause.

## Fixed read limit before capture

A different question follows from the noisy stock width comparison.
Can **memory alone at a fixed 128 KiB limit** improve stock response
even when every query still reads the entire heap? Keep the prior
eviction and verification rules, including the same unmodified server,
one fresh same-boot reference, alternating orders, budgets, 32 queries
and 5% gate. Make no claim for changing width from this comparison.

Use 12 identical-setting controls, three at each of 16, 32, 64 and
128 MiB. Then compare 16 → 128 MiB and 32 → 64 MiB in six pairs
each. Alternate the two comparisons and reverse member order on even
pairs. The latter tests the transition observed on the controller
with much closer maximum request sizes. Require all six controls
at the two respective endpoints to pass, median paired improvement
of at least 5%, and at least five positive pairs per comparison.
Report every A/A and comparison result. Treat this as a follow-up
selected after observing the prior controls. One new guest study,
one independent replacement only after competing work.

## Retained SQL result

At `4771a1a` the guest reproduced the controller's retained page
profiles. All 1,536 timed answers matched. Across the 144 receipts
there were 718 host samples and a 278 ms maximum gap. All 240
scheduler boundaries reconciled. There were no recorded worker
births or throttles. The existing active-worker check stays in
force for exposed runs. For each fully resident member the reader
requires zero heap reads in every measured scan before allowing
idle I/O workers. The Mac independently verified the results and
rejected all five corruptions as in the cold study.

The larger cache was faster in every measured pair. Both controls
failed qualification. The ranges quantify this sample, without a
repeatability or application latency claim. Each A/A sequence
alternates 16 and 256 MiB.

| Limit | A/A drift, % | Median saving | Interquartile range |
|---:|---|---:|---:|
| 24 KiB | −33.80, −0.43, +12.21, +1.74, +18.56, −0.47 | +57.76% | +55.48 to +58.81% |
| 128 KiB | −0.21, −5.60, +0.77, −4.96, −16.89, +0.74 | +71.88% | +71.50 to +71.99% |

Mean ms per prepared SELECT within each member. Odd pairs ran
16 MiB first. Each 256 MiB member hit all 4,425 pages per scan.

| Pair | 24 KiB · 16 → 256 MiB | Saving | 128 KiB · 16 → 256 MiB | Saving |
|---:|---:|---:|---:|---:|
| 1 | 93.670 → 30.943 | +66.97% | 111.989 → 31.402 | +71.96% |
| 2 | 69.121 → 31.097 | +55.01% | 109.531 → 30.878 | +71.81% |
| 3 | 68.066 → 33.307 | +51.07% | 110.222 → 30.802 | +72.05% |
| 4 | 74.439 → 32.099 | +56.88% | 111.699 → 31.278 | +72.00% |
| 5 | 79.093 → 32.709 | +58.64% | 107.722 → 32.072 | +70.23% |
| 6 | 75.250 → 30.953 | +58.87% | 110.695 → 31.657 | +71.40% |

Use the [supervised procedure](#reproduce) with study name
`retained`, replacing `lab.memory_probe` with `lab.retention` when
replaying the reference. For the memory-only cold study use
`fixed` with the original `lab.memory_probe` reference.

## CPU result

At `bf94791` all four registered checks passed in the diagnostic
build. At 128 KiB deferral left CPU nearly unchanged at 16 MiB,
but raised median paired CPU by 12.02% at 128 MiB. In the latter
case five of six pairs met all four thresholds. At 24 KiB five
pairs met them at 16 MiB and six at 128 MiB. Every paired trace
preserved the ordered ranges. These results concern the timing
of read submission inside the instrumented build. Signals are
not counts of actual wakeups.

Median paired changes from normal to deferred submission. The
first three changes are percentage points per request. Positive
CPU means more scheduled backend and worker time.

| MiB / KiB | Scans | Early | Wait | Signal | CPU |
|---|---|---:|---:|---:|---:|
| 16 / 24 | 1–32 | −99.86 | +80.61 | +80.71 | +29.93% |
| 16 / 24 | 1–8 | −99.86 | +80.12 | +80.25 | +31.35% |
| 16 / 24 | 9–32 | −99.86 | +81.02 | +81.12 | +29.92% |
| 16 / 128 | 1–32 | −0.07 | −1.34 | −1.34 | −2.34% |
| 16 / 128 | 1–8 | −0.07 | +0.06 | +0.10 | −0.64% |
| 16 / 128 | 9–32 | −0.07 | −0.60 | −0.61 | −1.39% |
| 128 / 24 | 1–32 | −99.86 | +81.04 | +81.10 | +32.76% |
| 128 / 24 | 1–8 | −99.86 | +78.00 | +78.06 | +34.49% |
| 128 / 24 | 9–32 | −99.86 | +81.44 | +81.49 | +32.70% |
| 128 / 128 | 1–32 | −98.21 | +98.16 | +98.16 | +12.02% |
| 128 / 128 | 1–8 | −98.21 | +98.12 | +98.12 | +7.09% |
| 128 / 128 | 9–32 | −98.21 | +98.18 | +98.18 | +13.10% |

The first eight scans can mask or exaggerate the effect. At 128 MiB
and 24 KiB, pair 3 went from −32.59% in scans 1–8 to +29.08% in
9–32. The deferred backend recorded 5,866 involuntary switches in
the first group, then 94, 5 and 5. At 16 MiB and 24 KiB, pair 1
remained negative in both windows. Its deferred backend recorded
5,915, 5,884, 5,901 and 1,789. Excluding the first group would not
remove this variability. Keep every pair.

Totals in scheduled ms per 32 scans, normal → deferred. The next
column gives paired changes in the same order. Normal ran first
in odd pairs. Quartiles use linear interpolation including endpoints.

| MiB / KiB | CPU ms per block | Change, % | Interquartile range, % |
|---|---|---|---|
| 16 / 24 | 3200.6 → 2468.4, 3168.1 → 4156.0, 2981.5 → 4081.1, 3077.9 → 3504.2, 3133.9 → 4032.4, 2969.5 → 3931.3 | −22.88, +31.18, +36.88, +13.85, +28.67, +32.39 | +17.55 to +32.09 |
| 16 / 128 | 4183.5 → 4050.9, 4214.3 → 4111.3, 4186.1 → 4092.2, 4209.5 → 4177.3, 4108.5 → 4183.2, 4162.3 → 3914.0 | −3.17, −2.44, −2.24, −0.77, +1.82, −5.97 | −2.99 to −1.14 |
| 128 / 24 | 3003.7 → 4203.0, 3171.2 → 4169.6, 3225.8 → 3673.8, 3021.2 → 4148.9, 3000.2 → 3863.5, 3131.3 → 4196.8 | +39.93, +31.48, +13.89, +37.33, +28.77, +34.03 | +29.45 to +36.50 |
| 128 / 128 | 1752.2 → 1962.0, 2059.7 → 1957.8, 1708.7 → 1935.8, 1721.8 → 1920.5, 1761.3 → 1973.7, 1749.7 → 1974.6 | +11.97, −4.95, +13.30, +11.54, +12.06, +12.86 | +11.65 to +12.66 |

The guest retained 1,536 scans with 144 clear receipts, 970 host
samples, a maximum gap of 271 ms, 240 scheduler boundaries and no
worker births or throttles. ARM64 replay at `b11a4bb` matched both
guest replays and rejected changes to the decision, transcript,
scheduler counters, settings and I/O evidence. The controller also
reproduced the report and independent recount.

## Fixed limit SQL result

At `74b05b5` the guest recorded all 1,536 responses with **zero
shared heap hits** and 4,425 heap reads per query. Even with this
forced eviction and the same 128 KiB limit, every pair favored the
larger budget. A change in cache hits cannot explain this result.
The actual ranges and submission pattern can both change. The
diagnostic does not isolate their respective contributions.

**Neither comparison qualified.** One identical-setting pair at
16 MiB and one at 32 MiB exceeded the 5% limit. Retain the full
series. All 144 receipts were clear across 698 host samples, with
a maximum gap of 303 ms. There were 240 scheduler boundaries, no
worker births and no recorded throttles. ARM64 verified both guest
replays and rejected the same five corruptions as in the other SQL
studies.

| Shared MiB | A/A drift, % | Median saving | Interquartile range | Passed |
|---|---|---:|---:|---|
| 16 → 128 | +0.57, −2.27, +2.78, −4.02, −9.73, −0.71 | +66.68% | +63.26 to +67.73% | No |
| 32 → 64 | −0.32, +1.46, +7.81, −0.54, −0.07, +2.60 | +31.89% | +29.80 to +32.90% | No |

Mean client ms per SELECT. The smaller budget ran first in odd
pairs. The A/A controls above alternate smaller and larger budgets.

| Pair | 16 → 128 MiB | Saving | 32 → 64 MiB | Saving |
|---:|---:|---:|---:|---:|
| 1 | 102.514 → 38.553 | +62.39% | 53.624 → 38.213 | +28.74% |
| 2 | 98.223 → 41.303 | +57.95% | 59.185 → 38.160 | +35.52% |
| 3 | 123.172 → 37.801 | +69.31% | 56.286 → 38.587 | +31.45% |
| 4 | 117.996 → 37.983 | +67.81% | 55.994 → 37.466 | +33.09% |
| 5 | 110.663 → 37.759 | +65.88% | 55.385 → 39.188 | +29.24% |
| 6 | 115.611 → 37.604 | +67.47% | 55.441 → 37.510 | +32.34% |

## Do the first eight scans explain the drift?

This is a post hoc check of the identical-setting controls, with
no change to any decision. For each of the first two SQL studies,
all five pairs with more than 5% drift over 32 calls also exceeded
5% over calls 9–32. In the retained study, one additional control
went from 4.96% drift overall to 5.97% in the later window.
Ignoring the first eight scans would leave substantial variation.

| Study and comparison | Controls | Over 5% in 1–8 | Over 5% in 9–32 | Over 5% in 1–32 |
|---|---:|---:|---:|---:|
| Evicted, 16 MiB | 6 | 1 | 3 | 3 |
| Evicted, 128 MiB | 6 | 2 | 2 | 2 |
| Retained, 24 KiB | 6 | 4 | 3 | 3 |
| Retained, 128 KiB | 6 | 1 | 3 | 2 |
| Fixed limit, 16 and 128 MiB | 6 | 2 | 0 | 1 |
| Fixed limit, 32 and 64 MiB | 6 | 4 | 2 | 1 |

In the first evicted 16 MiB control the second execution was 4.43%
faster in scans 1–8 and 33.50% faster in 9–32. In retained 24 KiB
control 3 the sign reversed, from 11.62% faster to 22.16% slower.
At the fixed 128 KiB limit, both failed controls had larger drift
in the first eight scans. The 16 MiB control went from −30.48% to
−1.47% and the 32 MiB control from +28.08% to +2.06%. In that
first window the respective backend involuntary switch counts were
19 versus 3,564 and 1,542 versus 443. Two *other* controls at 32
and 64 MiB crossed 5% in scans 9–32. A shorter window can change
which pairs look noisy. No exclusions or new verdicts follow.
These windows are parts of the same pair, never extra replicates.

To recount, run this after verifying each stock SQL report with
`bench.observer.check_memory`. The output gives signed percentage
drift in scans 1–8, 9–32 and 1–32. Positive means slower on the
second execution. Compare the last value to the original controls.

```sh
python3 - runs/review-a.json <<'PY'
import json, sys

with open(sys.argv[1]) as source:
    report = json.load(source)
axis = {"sql": "mb", "retained": "width", "fixed": "contrast"}[report["study"]]
for pair in report["pairs"]:
    if pair["step"] != "aa":
        continue
    label, i = str(pair[axis]), pair["ordinal"]
    drift = []
    for lo, hi in [(0, 8), (8, 32), (0, 32)]:
        a, b = [sum(m["us"][lo:hi]) for m in pair["members"]]
        drift.append(100 * (b - a) / a)
    assert drift[-1] == report["summary"][label]["controls"][i]
    print(label, i + 1, *drift)
PY
```

## Offline verification

SHA-256 of each private report including the final LF. For each
study both guest replays and the ARM64 replay matched byte for
byte. The controller reproduced each report and independent check.
These hashes identify the captured series. A new measurement has
different nonces and scheduler evidence.

| Study | Capture | ARM64 check | Report SHA-256 |
|---|---|---|---|
| `sql` | `bf94791` | `b11a4bb` | `494972433ea6f9348ed07d22bbe16bf3cead43dd91a3e768bbad4de0344323b4` |
| `retained` | `4771a1a` | `4771a1a` | `4ab23f410df3c1c0f27f719b6871886004628be73534249abcc5a4b53a5f034f` |
| `cpu` | `bf94791` | `b11a4bb` | `73a98ae412dbe30ff76473e761c956ec22b3ec6c71c048b712e68fd2f9090dba` |
| `fixed` | `74b05b5` | `74b05b5` | `5184fa0c51a54222fe119ba2f6fc39cc2eb63bddf9e2760270b6a775bbe47b7d` |
