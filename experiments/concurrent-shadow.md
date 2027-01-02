# 7d.1 and 7d.2 - Concurrent shadow copies

## Registration

At baseline `79a3ee8` one owner released [two slots](forwarding.md#independent-release-result).
The 7c.3 metadata results do not qualify page copies. Test whether
per-request release and reserving the requested number of pages reduce
refusals under overlap at fixed payload caps. Retain the reader and SQL
defaults. [Decision 0020](../docs/decisions/0020-shadow-admission.md) still applies.

### 7d.1 - Ownership

Use synthetic 8 KiB pages, one to sixteen per request, preallocated
before a run. Keep a unique reservation across the prefix and terminal
event in either order. Include publication, session, handle generation,
request, physical range and offsets. Compare all eligible bytes against
an independently generated pattern. Reject late, duplicate, wrong,
unverified, failed or mismatched replies, including a publication
switch and rollback. SQL cancellation does not erase completed I/O.
Report observer cancellations separately. Never let a peer write the
source. No allocation, I/O, waiting or retries inside the prefix copy.

Force cancellation before, during and after copy and race it with
release. Exercise a stalled reader, consumer loss, shutdown with pending
work, reuse and restart. Inject faults outside timings. Require exact
counts on scripted schedules, no false matches, duplicate releases,
stale completions, hidden loss or leaked reservations. Test real
overlap separately with 1, 4 and 16 producers and one or more consumers.
Do not require identical timing-dependent admission order. Check every
producer's ledger, and bound the whole process with a timeout. Compare
deterministic results on Windows and ARM64 and retain previous fixtures.

### 7d.2 - Capacity screen

Recount every timed non-advice completion in the verified 7c.3 matrix.
Preserve reservation order within each member. Reconcile all 40 journals,
1,280 scans, 3,551,470 ranges, 5,326,080 pages and 77,351 batches. Neither
copy time nor consumer release time was observed. This model assumes
the completed width is known on admission. Real requests can be longer.

Compare fixed 16-page reservations with shared exact reservations at
32, 128, 512 and 2,048 pages (256 KiB through 16 MiB). Release before
admission after 8 or 64 subsequent positions, with no reset between
scans of one member. Drop immediately on a full pool. Count lost pages,
refused ranges, peak and mean reserved pages including idle positions.
Use the same global payload cap for both. Account separately for
metadata and resident memory in the implementation. No time inference.

Choose the lowest total lost pages across both horizons. Break ties by
smaller payload then fixed before exact. Freeze that choice in Git
before validation. Compare a partitioned exact pool as a sensitivity
on synthetic input where producer identity is known. A partition
cannot borrow spare pages from another partition. This tests whether
isolation strands capacity under skew.

### Holdouts and native exercise

Use fresh seeds 701 through 705, depths 1, 4 and 16, uniform and skewed
traffic, and widths 1 through 16. Test 8, 64 and 128 outstanding
positions in the model. Include long single-page runs and bursts of
16-page reads. No retuning. Report loss even for a rejected candidate.

Run native closed-loop producers on the reserved Windows worker. Use
one consumer at depth one and two at higher depths. Generate payloads
outside the copy path. Separate normal, slow and stopped consumers.
Bound each native invocation to 60 seconds, 256 MiB process working
set and 16 MiB queued payload. Account for metadata, source buffers,
consumer scratch, CPU per role, queue residence, end-to-end p50/p95/p99,
successful pages/s and per-reader service. Record queue depth and
outstanding work at producer stop. Final drain is distinct from service
during load. Limit operational scripts to 20 minutes per job and
256 MiB of new reports per machine. Recheck household eligibility
before each managed job and retain exclusions.

First compare the 256 KiB fixed reference with itself. For the selected
candidate run five same-host pairs alternating order starting reference
first at each depth. Warm both with identical work. Report paired
deltas and inclusive quartiles. Timing is diagnostic if either arm
loses work, has different completed inputs, or A/A exceeds 5% for
throughput or p99. Require the paired middle half entirely above +5%
for an improvement or below -5% for a regression. Record overlap as
inconclusive. No absolute comparison between machines. Use untimed
replays for policy selection. Record instrumentation cost separately.

### Decision

Any unexplained result, unverified byte, failure to drain or unaccounted
range fails correctness. Any refusal, drop, missing or late response in
normal operation disqualifies complete coverage. A correct refusal under
injected failure is evidence of containment only. Never enlarge budgets
to turn a failed run into a pass. Before considering live bytes, review
the pinned PostgreSQL 19.0 paths, source invalidation, coverage and cost
separately. Require a new affirmative decision for a specified disposable
fixture, an off switch and peer-loss controls. PostgreSQL owns all answers.

## Selection before holdout

At `1102f85` run `python -m lab.shadow_capacity runs/confirmation.json runs/forward-matrix`
on the private 7c.3 evidence. Windows x86-64 and ARM64 macOS verified the
same screen (SHA-256 with LF, `a245e4107871412e025fe5a55a6f13901a033a2c25a3cf8a5139332508411d3e`).
Only the final CRLF on Windows differed. All 40 ordered width digests
and the original batch and page checks passed.

| Payload | Fixed losses at 8 / 64 | Exact losses at 8 / 64 | Exact peak at 64 | Exact mean at 64 |
|---|---:|---:|---:|---:|
| 256 KiB | 3,994,770 / 5,159,610 | 0 / 3,576,840 | 32 | 31.51 |
| 1 MiB | 0 / 4,659,960 | 0 / 913,490 | 128 | 79.49 |
| 4 MiB | 0 / 2,662,400 | 0 / 0 | 192 | 95.93 |
| 16 MiB | 0 / 0 | 0 / 0 | 192 | 95.93 |

All entries count pages. **Lock exact reservation at 512 pages (4 MiB)**.
This is the smallest tested zero-loss option across both horizons. The
peak was only 192 pages. This result cannot establish an optimal budget.
The next workload includes much wider reads. No substitution on failure.

For model validation use 4,096 arrivals per seed, depth and mix. Each
512-position cycle begins with 128 single pages and 64 full-width
ranges followed by 320 uniform widths. In the skew case send three
out of four requests to producer zero before random assignment of
the remaining quarter. Give each producer an equal partition for the
split sensitivity. Compare the reference, locked choice, split choice
and 16 MiB shared exact control on every input.

For native diagnostics use 4,096 total offers per invocation divided
equally between producers. Rotate deterministic widths 1 to 16 using
the seed. Precede each series by warmup. No pacing in normal service.
Hold a consumer for 100 microseconds per item in the slow control and
gate all consumption until producer stop in the stalled control.
Both are separate stress cases. Add one uninstrumented diagnostic
per depth with per-request latency sampling disabled. Collect process
peak working set and per-role thread CPU including their bookkeeping.
No comparisons across hardware. Fail the live gate on unresolved
generation or callback safety even if every synthetic operation passes.

## Model validation

At `87d7ea7` use `python -m lab.shadow_capacity --validate runs/screen.json`
with the exact screening output. Both reviewers reproduced the LF report
`8f57a5cc1be684ec93c20a0198b930cb71d3730092d8939c09bd39e4eafca1c0`.
Each column covers 30 cells and 929,010 offered pages.

| Lost pages | 8 positions | 64 positions | 128 positions |
|---|---:|---:|---:|
| Fixed 256 KiB | 696,465 | 899,796 | 912,441 |
| Exact 4 MiB | 0 | 184,752 | 532,002 |
| Partitioned exact 4 MiB | 67,646 | 385,147 | 598,153 |
| Exact 16 MiB | 0 | 0 | 0 |

The locked choice lost pages in all 60 longer cells. Reject a general
coverage claim. The 16 MiB control can hold 128 maximum-width ranges
by construction. Its result has no implication for a slower consumer.
Retain the locked choice. Add a separate 16 MiB diagnostic per depth
after the registered timing pairs, seed 701, without promotion or a
timing verdict.

## Ownership checks

At `3a9a7a4` build `cargo build --offline --locked --release --example page_queue`.
Run `target/release/examples/page_queue faults`, then `crash` (expected
exit 73 with a reservation) and `faults` again, each with a 60-second
parent timeout. No arguments name files. This is a private process exit
and restart, with no cross-process slots or persisted tokens.

Both native reviewers reproduced 10,752 overlapping pages under barriers,
six prefix pages in both event orders, 17 cancellation boundaries,
64 cancellation races, eight invalid replies and three publication
changes. Either cancellation or sealing can win a race. Exactly one
wins each time. Disconnect reclaimed two queued leases. Both reports
matched before and after the exit (SHA-256 with LF
`c2b4ddd02262a1d25d1374c54b4b1dae9b2460bd4247a6b7f2b216b09939bff8`).
All three previous shadow session reports were unchanged.

The pool allocates pages and control words before admission. A bounded
scan reserves the requested pages or releases partial reservations.
Under contention it may refuse a request even when some pages are free.
Each lease owns its pages through comparison. Only its stamped ticket
can finish or cancel it. A page lock must be immediately available
under exclusive ownership. A conflict fails the exercise. The page copy
does no channel work. Queue transport in the load driver is a separate
step outside this path. These private, synthetic tickets cannot prove
the safety of a PostgreSQL callback.

## Native result

At `4dc98ae` build the release example as above. On the reserved Windows
x86-64 host run `python -m lab.shadow_load runs/queue.gz --capture` once
with a fresh journal. Recompute with `python -m lab.shadow_load runs/queue.gz`.
All 54 processes exited successfully. Each offered 4,096 ranges (34,816
pages). All 221,184 offers reconciled. The only refused offers failed
bounded reservation. No accepted range went missing or failed comparison.
All reservations returned. These checks cover the exercised schedules.

The captured journal SHA-256 was
`65f4aec024c9af109d634eb666a61d7a5c9c20d3d4013601307ece92e96d6edb`.
The original report reproduced on a second Windows host and ARM64 macOS
(LF SHA-256 `31b7f89e8af158ac8d289d003cbe3c3e0d41bd774e61ef9070e14d4f836f9a71`).
At `fb04bcc` a stricter replay checked per-producer FIFO order and added
matched request counts by width without changing any prior field
(LF SHA-256 `652bfea355965cc6a39534e3d4111bc8c08a9d93332d8ca861310a751075229e`).
The ARM64 reviewer reproduced this extended report byte for byte at
`89b001c` and passed all four load tests. Independent replay verifies
the journal. Another capture can have different outcomes.

### Coverage

Each row sums five pairs on one arm, 174,080 pages in 20,480 requests.
Cap is in 8 KiB pages. The reference reserves 16 pages per request at
cap 32. The candidate reserves actual width at cap 512. This comparison
changes both policy and size. Live here means completed by the last
producer stop in a synthetic process. Total includes drain. Worst is
the minimum fraction of offered pages matched by any producer in any
one run. The two width columns each have 1,280 offered requests.

| Producers | Cap | During load | Total pages | Refused requests | Lost pages | Worst | Width 1 | Width 16 |
|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 32 | 44,113 | 44,204 | 15,339 | 129,876 | 22.21% | 461 | 491 |
| 1 | 512 | 172,050 | 173,734 | 29 | 346 | 99.01% | 1280 | 1275 |
| 4 | 32 | 10,622 | 10,737 | 19,248 | 163,343 | 4.25% | 75 | 95 |
| 4 | 512 | 156,089 | 157,836 | 1,387 | 16,244 | 78.64% | 1272 | 1077 |
| 16 | 32 | 1,417 | 1,492 | 20,298 | 172,588 | 0.00% | 14 | 12 |
| 16 | 512 | 52,284 | 54,392 | 12,232 | 119,688 | 14.52% | 953 | 256 |

Reject complete coverage. At 16 producers the candidate matched 31.25%
of pages after drain. The width breakdown is exploratory. Small reads
were much more likely to appear among matches. Success latency alone
therefore describes a selected subset. One reference producer got no
service. There is no fairness guarantee.

### Backlog and latency

Medians across five runs except maxima for peaks. Pending counts
unfinished accepted requests at stop. The pool mean samples admitted
pages on offers, including refusals. It excludes partial reservations
in progress. Queue depth uses time from just before send to receipt,
averaged over the run through drain. Arrivals sort first on ties for
the upper peak. Successful latency starts just before reservation,
after source generation, and ends after comparison. Times are medians
of per-run nearest-rank p50/p95/p99 in microseconds.

| Producers | Cap | Pending | Drain ms | Pool mean/peak | Queue mean/peak | Queue us | Successful us |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 32 | 2 | 0.011 | 29.4/32 | 0.66/2 | 2.3/14.1/42.0 | 12.0/23.2/52.4 |
| 1 | 512 | 36 | 0.146 | 306.3/512 | 34.42/63 | 147.5/197.4/231.1 | 155.1/206.2/240.3 |
| 4 | 32 | 2 | 0.015 | 30.7/32 | 0.78/2 | 6.0/15.2/39.7 | 16.4/29.5/53.0 |
| 4 | 512 | 41 | 0.118 | 479.6/512 | 54.00/69 | 130.9/328.3/402.7 | 144.3/341.7/420.1 |
| 16 | 32 | 2 | 0.008 | 31.0/32 | 1.62/2 | 8.1/558.5/643.6 | 18.3/580.9/654.9 |
| 16 | 512 | 54 | 0.252 | 488.7/512 | 70.37/105 | 200.7/1498.5/1788.6 | 220.5/1553.4/1811.5 |

### Resources

Rates count matched pages through producer stop and through the later
of last completion or producer stop respectively. CPU and millions of
cycles sum producer/consumer threads separately including bookkeeping.
Windows thread CPU can round down to zero on these short runs. Use the
cycle column to see activity. Report medians and maximum peak process
working set across the five runs.

| Producers | Cap | During load/s | Overall/s | CPU ms | Million cycles | Peak MiB |
|---:|---:|---:|---:|---:|---:|
| 1 | 32 | 1,107,617 | 1,108,643 | 0.00/0.00 | 31.96/27.79 | 4.66 |
| 1 | 512 | 1,928,951 | 1,929,281 | 31.25/15.62 | 71.85/72.53 | 8.59 |
| 4 | 32 | 1,040,570 | 1,035,309 | 0.00/0.00 | 31.35/9.48 | 5.17 |
| 4 | 512 | 2,951,663 | 2,952,506 | 62.50/31.25 | 170.88/85.02 | 9.32 |
| 16 | 32 | 176,286 | 186,625 | 0.00/0.00 | 46.80/1.63 | 6.92 |
| 16 | 512 | 1,728,778 | 1,733,199 | 0.00/0.00 | 276.15/33.72 | 10.93 |

The maximum across all processes was 24,580,096 bytes. At cap 512
the payload is 4 MiB, control storage 8,248 bytes and up to 155,648
bytes of channel descriptors. At cap 2,048 these were 16 MiB, 32,824
and 622,592 bytes. Each producer and consumer has 128 KiB scratch.
Logs hold up to 4,096 offers and space for 4,096 matches per consumer.
Allocator, runtime and channel overhead are included only in process
measurements. None of these sizes budgets PostgreSQL shared memory.

### Timing decision

Signed percent changes relative to the reference, with positive
meaning higher throughput or lower latency. Compare the second A/A
run to the first. Pairs are in seed order.

| Producers | Metric | A/A | Five paired changes | Q1 / median / Q3 |
|---:|---|---:|---|---|
| 1 | pages/s | +6.51 | +71.92 +74.02 +92.11 +17.07 +64.02 | +64.02 / +71.92 / +74.02 |
| 1 | p99 | +6.74 | -349.22 -354.01 -358.59 -747.54 -394.53 | -394.53 / -358.59 / -354.01 |
| 4 | pages/s | +4.43 | +174.09 +271.23 +128.85 +213.82 +151.98 | +151.98 / +174.09 / +213.82 |
| 4 | p99 | +18.89 | -868.81 -71.68 -707.55 -407.10 -1396.78 | -868.81 / -707.55 / -407.10 |
| 16 | pages/s | -89.84 | +261.82 +1560.89 +3810.99 +308.21 +772.98 | +308.21 / +772.98 / +1560.89 |
| 16 | p99 | -11.95 | -282.72 -7.81 +14.98 -176.61 -214.36 | -214.36 / -176.61 / -7.81 |

All timing verdicts are **inconclusive**. Every depth exceeded the
5% noise gate on at least one A/A metric and the arms completed
different work. Do not rank implementations by these rates.

### Controls

Single runs at seed 701. Normal at cap 512 repeats the first pair's
row here for context. Light omits request timestamps other than
completion. The effect changes direction and completed inputs differ
at higher concurrency. Sampling overhead remains unresolved.

| Producers | Cap | Mode | During load | Total pages | Refused requests | Lost pages | Pending | Drain ms | Overall/s |
|---:|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 1 | 512 | normal | 34,516 | 34,816 | 0 | 0 | 35 | 0.141 | 1,972,064 |
| 1 | 512 | light | 34,485 | 34,816 | 0 | 0 | 38 | 0.164 | 1,895,966 |
| 1 | 512 | slow | 229 | 741 | 3,975 | 34,075 | 94 | 55.647 | 10,157 |
| 1 | 512 | stalled | 0 | 512 | 4,034 | 34,304 | 62 | 0.443 | 30,603 |
| 1 | 2048 | normal | 33,728 | 34,816 | 0 | 0 | 128 | 0.627 | 1,536,377 |
| 4 | 512 | normal | 31,873 | 32,148 | 216 | 2,668 | 33 | 0.084 | 3,080,225 |
| 4 | 512 | light | 34,588 | 34,816 | 0 | 0 | 26 | 0.134 | 3,535,014 |
| 4 | 512 | slow | 289 | 801 | 3,960 | 34,015 | 102 | 35.412 | 17,216 |
| 4 | 512 | stalled | 0 | 512 | 4,031 | 34,304 | 65 | 0.373 | 36,269 |
| 4 | 2048 | normal | 33,632 | 34,715 | 9 | 101 | 127 | 0.618 | 2,009,458 |
| 16 | 512 | normal | 9,081 | 9,438 | 2,653 | 25,378 | 41 | 0.179 | 1,621,454 |
| 16 | 512 | light | 7,616 | 7,983 | 2,918 | 26,833 | 45 | 0.159 | 1,455,610 |
| 16 | 512 | slow | 111 | 623 | 4,004 | 34,193 | 76 | 25.299 | 20,364 |
| 16 | 512 | stalled | 0 | 512 | 4,033 | 34,304 | 63 | 0.315 | 86,937 |
| 16 | 2048 | normal | 23,789 | 25,545 | 902 | 9,271 | 206 | 1.085 | 1,710,171 |

Stopped consumers processed zero pages during load at every depth.
Counting drain as sustained service would hide the stall. Even the
larger control refused 902 requests at depth 16. The model's fixed
release horizon does not bound a real consumer. Keep defaults unchanged.
Next isolate service rate from buffer size with fixed arrivals and
compare width and producer coverage at equal offered work.
