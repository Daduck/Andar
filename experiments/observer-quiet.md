# 7b.1 · Stock stability and lower-cost capture

Registered before measurement. [Decision 0016](../docs/decisions/0016-range-observer.md)
holds. The [first observer](observer-results.md#paired-cost) failed the
timing criteria. Three stock comparisons were too noisy and the fourth
showed a 9.99% median loss. Preserve those results.

## First test the measurement

Hypothesis: summing a longer series of prepared executions reduces
short-window variation enough to distinguish a 5% cost. The primary
metric is the absolute percentage difference between two consecutive
executions of the same stock member, relative to the first. Lower is
better. Never use variation measured on a different host as a correction.

Use the reviewed stock PostgreSQL 19.0 executable from 7b on the original
controller. Pin its SHA-256, the input archive, release image and evaluator
revision before launch. Keep the [registered isolation](observer-study.md#build-and-isolation)
and [frozen fixture](frozen-results.md). Use one new cluster per cell,
network disabled, 512 MiB, two CPUs, no swap, one study at a time.
Limit each cell to 15 minutes and 128 MiB of evidence per stage.
Run sync at 8 and 128 KiB, then worker at 8 and 128 KiB.
Do not start other builds, trials or validation on that host during timing.

* Restart before every member. Keep 2 MiB of shared buffers, effective
  I/O concurrency 16, no parallel query or autovacuum, and one backend.
  Prepare the same aggregate scan. Exclude one warmup, then sum 64
  consecutive EXPLAIN execution times in microseconds, with ANALYZE,
  BUFFERS, JSON and per-node timing off. Use the same step boundaries
  for both sides. Retain every plan and answer. No trimming or retries.
* Require 50,000 rows scanned, 222 shared reads plus hits per scan,
  sum 8,750,175,000, positive durations and equal read and hit totals
  within each pair. Reject wrong versions, image, settings or input.
* Run three fresh stock pairs per cell in fixed order. Report all 12
  absolute differences. Require **every pair at or below 5%** and equal
  work before any candidate timing. Even when one fails, complete the
  other controls if safe. Missing pairs cannot pass. Record interrupted
  runs separately. Do not select a quiet subset.

## Candidate and decision

Hypothesis: emitting one fixed-width binary record per event removes
text formatting cost while keeping request identities and outcomes.
Preserve append order and all fields, including cross-process completion,
generation, status, raw result and fault markers. Specify the wire format
and validate whole records, including truncation and loss. Keep the old
text observer available for diagnosis. No batching that loses the tail on
error. Verify all [correctness and fault controls](observer-study.md#correctness)
on the same source and compiler settings before considering any timings.
Require two matching offline replays with the original Rust checks.

If both gates pass, use the same 64-scan members and the original
[paired protocol](observer-study.md#observer-cost). Collect a new stock
pair and five alternating stock/candidate pairs per cell. Keep every
signed result. Require full coverage, unchanged answers, equal work,
at most 5% stock variation, median change at least −5% and inclusive
lower quartile at least −10% in every cell. Any missing or failed gate
keeps the observer diagnostic only. This study cannot enable forwarding,
change live PostgreSQL behavior or authorize 7c.
