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
