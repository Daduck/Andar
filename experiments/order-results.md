# What changes under concurrent reads?

**Retain the current policies for comparison.** On this host the scan
detector protected A during serial reads. Under WSL2 at depth 16 it saved
only 1.80% of buffered file bytes. Replaying the observed cache lookup
order reproduced most of the extra reads. Start 4b with admission under
reordering. Treat lock contention as a separate question for 4c.

## Scope and reproduction

The [predeclared study](README.md#mixed-order-study) used revision
`a9ac1e1`, Rust 1.101.0 release with Cargo.lock, small mixed seed 42, a
32 MiB budget and 4,055 effective slots. Run [the local worker](campaigns.md#run-locally)
with [concurrency.json](concurrency.json) on a quiet machine. Open
[the monitor](../docs/progress-website.md#run-locally) for individual
pairs. Use separate clean checkouts for Windows and native Linux storage
in WSL2. Run them sequentially. Both environments used the same physical
x86-64 host. The warmed source fits in RAM. Device traffic is unknown.

Each environment completed 129 pairs across depths 1, 16 and 4.
Each depth included three reference calibration pairs, five A/A pairs,
15 comparisons and 20 observer overhead pairs. LRU won every reference
calibration. One WSL2 attempt at depth 1 lost a memory probe. The evaluator
excluded it and retried the pair. A subsequent change distinguishes an
exiting process from a live process with missing counters. No valid pair
was dropped. Each accepted member completed 100,000 A and 32,768 B reads.
The slowest B scan was 1.961 s on Windows and 0.646 s on WSL2, below 10 s.

## Paired improvements

Each cell gives the median percentage improvement of scan-resistant over
LRU and the inclusive interquartile range of five paired deltas. Positive
is better. A reduction in absolute latency is a positive improvement.
Depth 4 is diagnostic. The timing rule is descriptive.

| Environment | Depth | File bytes | A p99 | A throughput | Joint result |
|---|---:|---|---|---|---|
| Windows | 1 | +20.40 [20.40, 20.40] | +8.00 [4.81, 12.31] | +24.74 [24.21, 27.62] | Inconclusive |
| Windows | 16 | +20.37 [20.37, 20.37] | +23.20 [20.05, 28.63] | +34.65 [26.19, 36.78] | Inconclusive |
| Windows | 4 | +20.40 [20.40, 20.40] | +16.36 [13.76, 21.02] | +33.93 [30.79, 36.85] | Inconclusive |
| WSL2 | 1 | +20.40 [20.40, 20.40] | +5.55 [5.00, 7.22] | +27.85 [22.58, 28.87] | Mixed target met |
| WSL2 | 16 | +1.80 [1.73, 1.82] | −1.20 [−6.19, 3.28] | −0.45 [−2.96, 0.75] | Byte target missed |
| WSL2 | 4 | +20.20 [20.17, 20.21] | +3.91 [−17.84, 6.17] | +23.48 [18.25, 24.23] | Inconclusive |

A/A p99 and throughput tolerances in percentage points at depths 1, 16,
4 were respectively 7.69/4.74, 7.09/9.38, 4.70/5.58 on Windows and
2.72/1.96, 24.14/4.71, 25.24/7.91 on WSL2. A tolerance above 5 prevents
a timing pass even when the candidate's median looks favorable. The
[earlier Windows latency loss](first-results.md#buffered-file-trials)
did not repeat consistently. No general timing win is established.

CLOCK used about 6.9% more file bytes than LRU at all three depths in both
environments. Uncached buffered reads used about 150.5% more. On WSL2 at
depth 16 the uncached path achieved a median +110.64% A throughput versus
LRU. Reducing file reads can be expensive on a memory-resident source.

## Absolute values

Medians for the uninstrumented scan-resistant members. Throughput uses the
full measured interval. B elapsed spans the first B dispatch through the last
B completion. CPU and peak RSS are process measurements. Percentages above
use individual pairs before aggregation.

| Environment | Depth | File bytes | A p99 µs | A req/s | B p99 µs | B req/s | B elapsed s | CPU s | Peak RSS bytes |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Windows | 1 | 345949800 | 18.0 | 193794 | 23.7 | 63503 | 0.424 | 0.500 | 47857664 |
| Windows | 16 | 345933400 | 383.9 | 285894 | 722.2 | 93682 | 0.296 | 0.766 | 48361472 |
| Windows | 4 | 345949800 | 76.2 | 283139 | 125.6 | 92779 | 0.295 | 0.688 | 47198208 |
| WSL2 | 1 | 345949800 | 8.446 | 279423 | 12.949 | 91561 | 0.306 | 0.360 | 44584960 |
| WSL2 | 16 | 426728000 | 166.842 | 580258 | 225.036 | 190139 | 0.124 | 1.500 | 44978176 |
| WSL2 | 4 | 346810800 | 27.823 | 862858 | 17.854 | 282741 | 0.080 | 0.410 | 44453888 |

## Where the difference appeared

Medians across five observed scan-resistant trials at depth 16. The first
three orders use immediate serial fills. Actual replays preserve lookup,
publication and overlapping misses. Medians are taken per column, so
differences of medians need not sum to the median difference.

| Environment | Order | A misses | B discontinuities | B admissions | Followers | File reads |
|---|---|---:|---:|---:|---:|---:|
| Both | Original | 9421 | 0 | 7 | 0 | 42189 |
| Windows | Dispatch | 9421 | 3 | 16 | 0 | 42189 |
| Windows | Lookup | 9422 | 3 | 16 | 0 | 42190 |
| Windows | Actual | 9422 | 3 | 16 | 1 | 42187 |
| WSL2 | Dispatch | 9423 | 9 | 46 | 0 | 42191 |
| WSL2 | Lookup | 19485 | 15429 | 30438 | 0 | 52253 |
| WSL2 | Actual | 19518 | 15429 | 30438 | 33 | 52245 |

At depth 16, cumulative mutex wait, hold and condition wait were
72.39/49.93/0.059 ms on Windows and 2606.95/95.89/2.93 ms on WSL2.
The respective logical 8 KiB copy counts were 100020 and 130479.
Waiters woke 3 and 79 times. Concurrent waits overlap. These sums cannot
be subtracted from elapsed time to predict a faster implementation.

The probe changes scheduling. Median paired A throughput improvements
with observation enabled versus disabled at depths 1, 16 and 4 were
−12.07%, −3.45%, +0.92% on Windows and −14.14%, −36.76%, −26.64% on
WSL2. In the WSL2 depth 16 observer pairs, file bytes also worsened by
0.53%. The order replays explain the captured behavior. Exact rates of
reordering without a probe remain unknown.

For 4b, compare the existing detector with a bounded reorder window and
a probation policy at equal total bytes. For 4c, hold policy fixed and
test one reduction in lock scope against the same controls. Keep the
reference until the additional workloads, repeatability and independent
confirmation checks pass. No inference about SQL or SSD savings follows.

## Campaign recovery and confirmation

In a separate simulation study at `5a2cb7b`, the worker was killed during
the second job. A pause and restart preserved the first result and charged
the full 30-second reservation for the lost attempt. Eight unique jobs
finished in nine attempts. The live view recorded the interruption and
retry. A second campaign changed only the alias to `holdout` and seeds
to 103, 107, 109, 113, 127, 131, 137 and 139. Both used the same fixed LRU.

| Mixed simulation | Original median [IQR], n=8 | Holdout median [IQR], n=8 |
|---|---|---|
| CLOCK | −6.91% [−7.00, −6.88] | −6.95% [−7.12, −6.87] |
| Scan-resistant | +20.41% [20.36, 20.47] | +20.34% [20.33, 20.38] |

The confirmed improvement concerns simulated source bytes on this workload.
The standalone demo chose CLOCK for uniform seed 2. The campaign still
compared CLOCK's 87,414 misses with LRU's 87,436.
