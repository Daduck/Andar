# E4 and 4c | one physical host, protocol 1

Pre-registration following the [1,104 pairs](policy-results.md) and
[order study](order-results.md). Preserve those controls and the v1 fixtures.
All claims are hypotheses. No score changes defaults or authorizes another
implementation, network work, publication or deployment.

## Policy selection

Can nearby admission or probation settings improve the worst trade-off
per occupied worker-hour? Compare independent arms on the same closed set.
W(w,t) bypasses from t distinct blocks in a trailing w-block bitmap.
Q(n) promotes on the second resident touch and prefers probation victims
above n/16 of capacity. Fixed order, one point per round per arm:

    W16/4 Q8 W8/4 Q2 W32/16 Q12 W16/8 Q14 W8/6 Q15 W32/4 W16/12

Adaptive starts with the same two anchors. On every third round explore
the first untested fixed point. Otherwise take the closest unused relative
of the best verified score, then the next best family if exhausted.
Distance is Manhattan on raw parameters, ties in fixed order. Record
lineage, selection and cost. Repeat between arms deliberately for equal
work accounting, never within an arm. Alternate arm order. Compare best
score and gain from round one per charged arm hour at matched rounds.
These are screening results, independent of shared file validation.

* Check candidate identity, byte accounting and cached values. Simulate
  small seed 42 twice, checking identical results at **16 and 32 MiB**
  including indices, histories and 16 flight buffers. Controls are LRU,
  CLOCK, exact, Window-32, Resident 2Q and direct. Use all twelve v2
  schedules (mixed, order-4/16/64, shuffle, repeat, alternate, both shifts,
  recurring, uniform and A alone). Use serial immediate fills.
* Replay mixed with deterministic reversed groups of 16 requests within
  warm and measured phases, at both budgets. This is a sensitivity test.
  For each cell compute signed source-byte savings against the lower
  of LRU and CLOCK (LRU ties). Score = equal-cell mean across 24 original
  cells plus half the negative part of the worst across all 26 cells.
  Report mean and worst separately. Select each arm's highest score
  even if negative for investigation. Collapse identical finalists.
* Freeze before buffered validation. Check full answers for each path
  and depth before timing, bind every pair to the same verified snapshot.
  Use small 32 MiB, seed 42, all twelve schedules, depths 1 and 16.
  Reserve fresh **86028121 mixed and 86028123 order-32** (new schedule)
  exclusively for a separate final pass at both depths. These inputs
  become observed after this study. Never use 101 as a holdout.
  Recheck both policy finalists and the engine challenger regardless of sign.

## Engine and measurement

Hypothesis: on uncontended fills, discarding a page-sized flight record
and constructing an unused published result under the mutex adds work.
Test a no-follower publication fast path, retaining the same LRU,
arena, notifications, coalescing, payload copies to callers, snapshot,
buffered API and offered load. Keep the reference selectable. No other
engine changes. Target at depth 16 mixed: at least +10% A requests/s
and +5% A p99 improvement, both resolved, with the same result on fresh
mixed. Require guardrails across primary cells. Profile lock wait, hold,
wakeups and logical page copies separately with actual-order replay.
Compare five observed/unobserved pairs per engine on development mixed
at 1, 4 and 16. Include plain direct vs LRU there. Depth 4 is diagnostic.

Apply the [paired protocol](README.md#comparison-protocol). Three alternating
LRU/CLOCK calibration pairs per cell for policy reference. LRU always for
engine and direct. Five A/A pairs per distinct reference before comparison,
then five alternating fresh-process pairs per contrast. Extend A/A and
plain comparisons to nine for a cell if any initial A/A A p99 or rate
band exceeds 5% or a measured A/A member takes under 100 ms. Freeze
after that. Report medians, inclusive IQR, absolute levels and signed
paired changes. Treat unresolved bands as inconclusive. Use zero
tolerance only on deterministic counters. Diagnostic overhead describes
probe cost, never eligibility.

Require complete answers, B scan within 10 seconds, no active A p99 or
rate median loss above 5%, no unresolved primary metrics and no byte
regression above 5% on any primary schedule. Policy needs at least 20%
fewer mixed file bytes at both depths in development and confirmation.
Only consider a combination after both pass separately. Inspect per-cell
non-dominance on bytes, rate, A p99, CPU and peak RSS descriptively.
No device, SQL or cross-machine inference.

## First bounded series

One locked release on WSL2, no competing Windows work. Six rounds per
arm, stop after five rounds without progress by either arm. Up to 3,600
occupied seconds, 60,000 lane seconds, 1,200 attempts, 1,024 MiB peak
worker RSS and 5,120 MiB disk. Equal 120 seconds per arm for screening,
shared control and validation cost outside the arm comparison but inside
total limits. Exercise one forced interruption during setup. Charge lost
reservations in full. Retain failures and stop on hard validation,
resource or scan failures. No winner is an acceptable outcome.
