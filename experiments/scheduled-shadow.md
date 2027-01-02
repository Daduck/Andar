# Scheduled page copies (7d.4)

## Registration before measurement

Baseline `68f119c`. [The closed loop](concurrent-shadow.md#coverage)
missed 119,688 of 174,080 pages at 16 producers. Its request rate
depended on reservation cost. Test whether service capacity, width bias
and the bounded scan explain losses separately. Retain the [live
prohibition](../docs/decisions/0021-live-shadow-review.md).

### Screen

Offer 2,048 requests per cell. Use the first 2,048 completed widths
of each of the 40 verified [7c.3 members](forward-confirmation.md#physical-result)
as a historical sensitivity. Only width and order are recorded inputs.
All owners, gaps and service costs here are synthetic. Cross-check
the full member hashes against the original screen. Use independent
synthetic inputs with rotating widths 1 through 16. Assign requests
round robin to 1, 4 or 16 producers. For skew give producer zero
three of four offers, distributing the rest round robin. Assign global
request i to consumer i modulo consumer count. Model FIFO service
at 2 + width microseconds per request, then release immediately.
Use an event clock independent of completion. Release before admission
on ties and count every refusal. Include bursts of 32 simultaneous
arrivals, slow service (eightfold) and periodic 2 ms pauses every
128 positions per consumer. Gaps of 2, 10 and 50 microseconds
span overload and slack. Use 1, 2 and 4 consumers.

Reference fixed 16 pages per request with 32 pages total. Compare
exact reservation in 512 shared pages with a 512-page variant
protecting the first 16 pages per producer and sharing the rest.
Test whether protection prevents starvation at acceptable overall
loss. No borrowing of private pages. Select the least total lost
pages on the synthetic grid (seed 811, five modes). Break ties by
better worst producer coverage then shared. Freeze the choice in Git
before new synthetic seeds 901 through 905. Historical sensitivity
uses 16 producers, two consumers, steady arrivals and the same three
gaps. No choice from history or holdouts.

### Native checks

Use a fresh release build on one reserved Windows x86-64 host. Every
request has a precomputed due time relative to one start. Never shift
future deadlines or skip late offers. Record actual issue after pattern
generation. A slow generator creates visible lag. Report both scheduled
and actual latency. Measure reservation time and probe count separately.
Compare the same exact policy with a relaxed busy-page check before
claiming a page to test failed atomic traffic. This check is advisory.
Only an atomic claim grants ownership. No unbounded retry.

Normal gate for a small pilot is **all** steady 50 us cells at
1, 4 and 16 producers with two consumers on five fresh seeds. This
offers 20,000 ranges/s (170,000 pages/s for the uniform stream).
It is a declared synthetic target, not a measured PostgreSQL rate.
Require zero losses per producer and width, no unmatched or wrong
bytes, no leaks, p99 issue lag at most 1 ms and all admitted requests
finished within 5 ms after the final deadline. Report failures even
if the machine cannot sustain the driver. Track increasing backlog
at equal time cuts. A passing cell is not a general capacity guarantee.

Warm up before timing. Use the unmodified claim order and the
busy-page check on the frozen policy in five alternating pairs per
depth, reference first on odd seeds. Use two identical reference
runs per depth for A/A. Add fixed 256 KiB and shared exact 4 MiB
controls and a reduced instrumentation check. Sweep 200, 50, 10
and 2 us at each depth. Vary consumers separately at depth 16.
Include burst, skew, slow, periodically stopped and entirely stopped
consumers. Report the first observed failure as load increases and
any reversals. These one-shot diagnostics cannot qualify timing.
Report probes and failed claims by outcome, guard overhead, queue
depth, peak working set, CPU by role, successful pages per second,
p50/p95/p99, service before stop and final drain separately.

Use the [comparison protocol](README.md#comparison-protocol). Reject
timing conclusions on losses, different completed inputs, missed
normal deadlines, A/A drift over 5% on throughput or p99, or a middle
half not wholly outside +/-5%. Do not use absolute cross-host times.
Bound each invocation to 60 s and 256 MiB RSS, each managed job to
20 minutes and new journals to 256 MiB per machine. Cap candidate
payload at 4 MiB. Check the original cancellation and crash controls,
and independently replay on ARM64 and the controller.

### Source and callback investigation

Use only the pinned PostgreSQL 19.0 source and disposable synthetic
clusters. Preserve stock. Test a separate build with the diagnostic
disabled by default. Check sync and worker completion, prefix errors,
checksums, process boundaries and cleanup. No page export from a live
server. Use closed snapshots and explicit mutation challenges, including
rollback, hints, freeze, checkpoint, maintenance, rewrite and address
reuse. A single unguarded path defeats a writer guarantee. Distinguish
scripted replay from an enforced fence. No SQL timing or live comparison
during diagnosis. Limit the source build to four jobs and one hour,
each isolated database exercise to 15 minutes and 512 MiB of fixture
storage. Retain interrupted and negative results.

Only a new affirmative decision satisfying all [reopening criteria](../docs/decisions/0021-live-shadow-review.md#reopening-criteria)
can start 7d.5. Keep PostgreSQL authoritative for all answers.

## Frozen choice

At `e81d138`, run `python -m lab.scheduled --history runs/prior runs/screen.json`
with the qualified 7c.3 confirmation and matrix in `prior` and the
[7d.2 screen](concurrent-shadow.md#selection-before-holdout). Windows
x86-64 and ARM64 macOS produced the same report (LF SHA-256
`7607255e3543e6ba5d83f93f60901c5c8401a885a75f6c8bf6dfe35b54e964d1`).

| Policy | Screen lost / 2,350,080 | Worst producer served | Historical lost / 491,100 |
|---|---:|---:|---:|
| Fixed 256 KiB | 1,251,570 | 0% | 40,860 |
| Shared exact 4 MiB | 719,388 | 3.0330% | 14,430 |
| Protected 4 MiB | 720,469 | 3.5845% | 14,630 |

Lock **shared exact, 512 pages** for validation. The floor improved
the worst synthetic share but lost 1,081 additional pages in 135 cells.
All modeled losses on the recorded prefixes occurred at 2 us. The 120
history cells per arm count the same widths at three assumed rates.
They do not measure SQL load. Holdout command is
`python -m lab.scheduled --holdout`.

Use the original shared scan as the qualification reference. Test
the advisory check separately. A failure of the locked reference
cannot be replaced with a better diagnostic. Sweep at seed 901,
reusing the first normal reference at 50 us. For consumer count use
10 us at depth 16, for disturbances use 50 us with two consumers.
Slow adds 100 us per accepted request. Periodic adds 2 ms at the
registered positions. The stopped control waits for producer stop.
Do not treat OS sleep as precise service. Compare the reduced sample
to seed 901 with reservation timing omitted. Include every offer in
issue lag. Require both the 1 ms p99 and the 5 ms final bound even
if all bytes matched.

## Holdouts

At `8678c7e` both hosts reproduced 2,025 model rows (LF SHA-256
`a0925a95eaf108dfd101c2279bd2c2bb8d80caed87534e8efd044cd9e7d43e49`).
Of 11,750,400 pages per policy, fixed lost 6,214,713, shared exact
3,614,355 and protected 3,625,247. Worst producer service was 0%,
1.4705% and 2.2058% respectively. All three covered the 261,120
normal pages in the model. The floor again improved the minimum
without winning the registered comparison.

## Database controls before execution

Compare three cold boots per method on a synthetic 50,000-row heap
after VACUUM FREEZE and checkpoint. Run stock, diagnostic off and
metadata only. Require sum 8,750,175,000 and all 222 main-fork pages
in the enabled scan. Join by boot, owner, handle, generation and
offset. Require successful page verification before termination and
final completion. Record the completing process separately. Include
one short read and retry, I/O failure, damaged checksum, ignored
checksum and zero-on-error on disposable clones. Count no invalid
page as eligible. Probe cancellation and backend loss separately.
Use no client byte comparison or copies from the callback.

Challenge a single small heap with read-only scans before and after
freeze, update and rollback, checkpoint, rewrite, truncate, refill
and restart. Inspect relation bytes only with the cluster stopped.
Check SQL values separately. Test if file permissions alone allow
a useful immutable source. Do not waive missing coverage, stale
identity, critical section or source gates on a successful scan.

## Additional source challenge

File permissions denied the read on both engines. Before deciding
on source isolation, test an alternative on the same stock build.
Hold a table SHARE lock in a dedicated backend. Set a short lock
timeout in a separate connection and challenge UPDATE, TRUNCATE,
VACUUM and VACUUM FULL. Require lock timeouts, an unchanged SQL sum
and a successful read-only transaction. Stop the holder by terminating
its backend. Check that the lock disappears and an update can proceed.
Run on separate one-page relations with and without freeze. Compare
only after clean stops. No client or maintenance writer may intervene
during the protected read. An unchanged page in one run does not
prove a general writer fence.

## Lock follow-up registration

The first SHARE exercise blocked all four operations on each table.
The plain heap changed after the read and checkpoint, the frozen
heap did not. Test a further independent challenge on two fresh
frozen heaps. A concurrent row lock can change a tuple header
without an UPDATE. Try SELECT FOR UPDATE in a separate writable
session during SHARE and EXCLUSIVE table locks. Require either a
lock timeout or a returned row followed by rollback. Retain the
other four writer checks. Compare stopped snapshots and SQL sums
separately. This tests a privileged second session and does not
assume a read-only role can take row locks.

## Native result

Build `cargo build --offline --locked --release --example page_queue`
at `f348837` on an eligible Windows x86-64 host. Use a fresh journal
with `python -m lab.scheduled_load runs/paced.gz --capture`, then
replay without the flag. On the current revision add `--decision`
to the replay for the registered normal and timing gates. The 73
processes offered 149,504 ranges containing 1,270,784 synthetic pages.
No accepted range failed byte comparison or went missing. All processes
drained and passed their limits. The separate fault suite passed before
and after the deliberate exit 73.

The compressed journal SHA-256 was
`583296490594364eab01329640dc841128df4d2611036c438d165a3cb031f759`.
The controller and ARM64 macOS reviewer reproduced the original host
report (LF SHA-256
`aa71f4dc957a6b982756c3a5d93f5b3abda9d10d99e7158b79271881b6eefdba`).
ARM64 also reproduced the deterministic fault report. A fresh capture
can differ. Compare timings only within the original capture.

### Normal coverage

**15/15 locked runs passed.** The 4 MiB shared pool matched all
261,120 pages, including every reader and width. Of those, 261,060
finished by producer stop. One range per run remained. The maximum
drain was 20.9 us. The largest p99 issue lag was 596.2 us against
1,000 us. All work ended within 25.7 us of the final deadline against
5,000 us. The advisory precheck also passed its 15 runs.

Each row covers five runs. Exact uses atomic claims throughout.
Check skips apparently busy pages before attempting the same claim.
Report maxima for tail after last deadline and per-run p99 issue lag.
Other columns give the medians of nearest-rank p50/p95/p99 in us.
Scheduled latency includes lateness. Actual starts at issue. Both
end at successful comparison. Reservation includes failed attempts
where present. Queue starts just before handoff.

| Producers | Scan | Tail | Lag p99 | Scheduled | Actual | Reserve | Queue |
|---:|---|---:|---:|---|---|---|---|
| 1 | exact | 25.7 | 0.1 | 14.6/37.7/52.5 | 14.6/37.7/52.4 | 0.2/0.3/0.5 | 5.6/31.0/39.9 |
| 1 | check | 16.8 | 0.1 | 14.2/27.0/50.9 | 14.2/26.8/50.7 | 0.2/0.4/0.5 | 5.5/13.1/39.3 |
| 4 | exact | 13.8 | 163.3 | 15.2/43.1/54.1 | 15.2/43.0/54.1 | 0.2/0.4/0.5 | 5.9/34.8/40.9 |
| 4 | check | 14.0 | 0.1 | 14.8/40.0/52.2 | 14.8/40.0/52.2 | 0.3/0.4/0.5 | 5.9/31.7/39.6 |
| 16 | exact | 15.3 | 596.2 | 13.3/53.9/1080.3 | 13.2/24.1/888.0 | 0.3/0.5/0.7 | 3.7/8.2/886.5 |
| 16 | check | 18.4 | 708.0 | 13.5/178.7/1261.3 | 13.4/142.9/1240.7 | 0.3/0.5/0.6 | 3.7/129.9/1224.5 |

Pool mean samples admitted pages at offers. Queue depth uses the
integral of handoff time over elapsed time, arrivals first on ties.
Rates count matched pages through producer stop and through final
drain. CPU and cycles are summed by producer/consumer role. CPU
includes driver busy-wait pacing and can round to zero for a short
thread. Never project these CPU values onto a database callback.
Use medians except for maxima of peak values.

| Producers | Scan | Pool mean/peak | Queue mean/peak | During/s | Total/s | CPU ms | Million cycles | RSS MiB |
|---:|---|---|---|---:|---:|---|---|---:|
| 1 | exact | 8.7/30 | 0.15/2 | 170036 | 170065 | 109.38/15.62 | 410.02/80.77 | 8.81 |
| 1 | check | 8.7/30 | 0.14/2 | 170033 | 170065 | 93.75/46.88 | 409.93/79.48 | 8.8 |
| 4 | exact | 8.8/59 | 0.17/5 | 170032 | 170064 | 375.00/0.00 | 1637.80/82.89 | 9.23 |
| 4 | check | 8.7/33 | 0.15/3 | 170031 | 170061 | 437.50/31.25 | 1638.13/81.35 | 9.23 |
| 16 | exact | 12.6/302 | 0.55/36 | 170034 | 170062 | 1671.88/31.25 | 6353.40/78.49 | 11.15 |
| 16 | check | 14.8/306 | 0.85/36 | 170029 | 170059 | 1625.00/15.62 | 6360.80/79.09 | 11.12 |

Maximum process peak across all 73 was 12,005,376 bytes. At most
512 payload pages, 8,248 pool metadata bytes, 278,528 bytes of
channel descriptors, 128 KiB scratch per thread and bounded logs
for 2,048 offers and completions. RSS includes runtime overhead.

### Paired cost

Signed improvements in percent. Higher pages/s or lower scheduled
p99 is positive. Pairs are in seed order. **All timing comparisons
are inconclusive** because repeated reference p99 differed by more
than 5% at every depth. Paced throughput near the offered rate cannot
rank headroom. Keep the existing default.

| Producers | Metric | A/A | Five pairs | Q1 / median / Q3 |
|---:|---|---:|---|---|
| 1 | pages/s | -0.0010 | -0.0007 -0.0002 -0.0015 +0.0087 +0.0006 | -0.0007 / -0.0002 / +0.0006 |
| 1 | p99 | +73.1695 | -4.8880 +3.6053 +2.9197 +1.1650 +9.5238 | +1.1650 / +2.9197 / +3.6053 |
| 4 | pages/s | +0.0000 | -0.0002 -0.0018 +0.0014 -0.0028 +0.0000 | -0.0018 / -0.0002 / +0.0000 |
| 4 | p99 | +5.2632 | +0.7394 +3.5120 +76.5902 -1.0417 +0.1961 | +0.1961 / +0.7394 / +3.5120 |
| 16 | pages/s | +0.0005 | -0.0018 -0.0011 -0.0061 -0.0007 +0.0021 | -0.0018 / -0.0011 / -0.0007 |
| 16 | p99 | +6.1620 | -16.7546 -5.8798 -23.3124 -59.0352 +28.5908 | -23.3124 / -16.7546 / -5.8798 |

Omitting reservation timestamps at seed 901 changed scheduled p99
by -10.18%, +0.18% and -169.48% in improvement units. The last run
missed the issue lag limit. One light control per depth cannot
isolate instrumentation cost.

### Overload and fairness

One observation per row, including seed 901 from the paired reference
at 50 us. Each row has 17,408 offered pages. Refusals count requests,
loss and during-load service count pages. Pending counts accepted
requests at producer stop. Worst is the lowest producer page coverage
after drain. Backlog counts scheduled requests still unmatched at
quarters of the arrival horizon, including late offers and refusals.
Pass applies only the same loss and deadline checks to that cell.

| Producers | Lanes | Gap us | Mode | Scan | Refused | Lost | During | Pending | Drain us | Lag p99 us | Worst % | Backlog | Result |
|---:|---:|---:|---|---|---:|---:|---:|---:|---:|---:|---:|---|---|
| 1 | 2 | 50 | steady | exact | 0 | 0 | 17402 | 1 | 5.8 | 0.1 | 100.0 | 0/0/0/1 | pass |
| 1 | 2 | 50 | steady | fixed | 0 | 0 | 17402 | 1 | 6.2 | 0.1 | 100.0 | 0/0/0/1 | pass |
| 1 | 2 | 50 | steady | light | 0 | 0 | 17402 | 1 | 27.5 | 0.1 | 100.0 | 0/0/0/1 | pass |
| 1 | 2 | 200 | steady | exact | 0 | 0 | 17402 | 1 | 30.8 | 45.0 | 100.0 | 0/1/0/1 | pass |
| 1 | 2 | 200 | steady | check | 0 | 0 | 17402 | 1 | 31.1 | 0.1 | 100.0 | 0/0/0/1 | pass |
| 1 | 2 | 10 | steady | exact | 0 | 0 | 17402 | 1 | 5.1 | 0.8 | 100.0 | 1/1/1/2 | pass |
| 1 | 2 | 10 | steady | check | 0 | 0 | 17402 | 1 | 8.5 | 1.2 | 100.0 | 1/1/1/1 | pass |
| 1 | 2 | 2 | steady | exact | 0 | 0 | 17390 | 2 | 13.2 | 4389.7 | 100.0 | 286/555/821/1075 | fail |
| 1 | 2 | 2 | steady | check | 0 | 0 | 17389 | 3 | 6.8 | 4707.1 | 100.0 | 289/571/847/1122 | fail |
| 4 | 2 | 50 | steady | exact | 0 | 0 | 17402 | 1 | 7.5 | 0.1 | 100.0 | 0/0/1/1 | pass |
| 4 | 2 | 50 | steady | fixed | 0 | 0 | 17402 | 1 | 7.7 | 0.1 | 100.0 | 0/0/0/1 | pass |
| 4 | 2 | 50 | steady | light | 0 | 0 | 17402 | 1 | 7.4 | 0.1 | 100.0 | 0/0/1/1 | pass |
| 4 | 2 | 200 | steady | exact | 0 | 0 | 17402 | 1 | 41.1 | 0.1 | 100.0 | 0/0/0/1 | pass |
| 4 | 2 | 200 | steady | check | 0 | 0 | 17402 | 1 | 50.3 | 0.1 | 100.0 | 0/0/0/1 | pass |
| 4 | 2 | 10 | steady | exact | 0 | 0 | 17408 | 0 | 0.0 | 0.1 | 100.0 | 1/1/1/1 | pass |
| 4 | 2 | 10 | steady | check | 0 | 0 | 17408 | 0 | 0.0 | 0.1 | 100.0 | 1/1/1/1 | pass |
| 4 | 2 | 2 | steady | exact | 114 | 1341 | 15640 | 51 | 167.2 | 869.6 | 91.73 | 145/266/385/504 | fail |
| 4 | 2 | 2 | steady | check | 342 | 3980 | 13125 | 36 | 128.9 | 39.3 | 75.67 | 138/227/318/403 | fail |
| 16 | 2 | 50 | steady | exact | 0 | 0 | 17402 | 1 | 8.4 | 63.3 | 100.0 | 0/0/0/1 | pass |
| 16 | 2 | 50 | steady | fixed | 123 | 1032 | 16370 | 1 | 9.8 | 98.4 | 92.74 | 35/61/99/124 | fail |
| 16 | 2 | 50 | steady | light | 0 | 0 | 17402 | 1 | 5.2 | 2895.2 | 100.0 | 1/2/6/1 | fail |
| 16 | 2 | 200 | steady | exact | 0 | 0 | 17402 | 1 | 6.6 | 30.2 | 100.0 | 0/0/0/1 | pass |
| 16 | 2 | 200 | steady | check | 0 | 0 | 17402 | 1 | 6.5 | 6.5 | 100.0 | 0/0/0/1 | pass |
| 16 | 2 | 10 | steady | exact | 93 | 819 | 16589 | 0 | 0.0 | 913.3 | 92.92 | 67/94/94/101 | fail |
| 16 | 2 | 10 | steady | check | 149 | 1302 | 16106 | 0 | 0.0 | 203.7 | 90.9 | 105/203/150/152 | fail |
| 16 | 2 | 2 | steady | exact | 904 | 8584 | 8620 | 24 | 117.9 | 1599.2 | 32.81 | 183/337/726/1026 | fail |
| 16 | 2 | 2 | steady | check | 1176 | 10950 | 6458 | 0 | 0.0 | 1504.8 | 24.72 | 512/948/1097/1267 | fail |
| 16 | 1 | 10 | steady | exact | 267 | 2317 | 15091 | 0 | 0.0 | 485.4 | 84.47 | 88/203/286/270 | fail |
| 16 | 4 | 10 | steady | exact | 132 | 1121 | 16287 | 0 | 0.0 | 936.1 | 91.54 | 111/111/137/135 | fail |
| 16 | 2 | 50 | burst | exact | 0 | 0 | 17408 | 0 | 0.0 | 166.8 | 100.0 | 0/0/16/32 | pass |
| 16 | 2 | 50 | skew | exact | 0 | 0 | 17402 | 1 | 45.0 | 842.0 | 100.0 | 0/0/0/1 | pass |
| 16 | 2 | 50 | slow | exact | 1553 | 14993 | 1906 | 141 | 45807.0 | 402.8 | 9.38 | 422/836/1248/1694 | fail |
| 16 | 2 | 50 | periodic | exact | 5 | 40 | 17361 | 2 | 2891.1 | 17.7 | 98.71 | 2/7/7/7 | fail |
| 16 | 2 | 50 | stalled | exact | 1985 | 16896 | 0 | 63 | 300.7 | 550.9 | 1.93 | 512/1024/1536/2048 | fail |

The first failure as load increased was 500,000 requests/s at one
and four producers and 100,000/s at 16. There was no later recovery
in this grid. The one-producer 2 us run eventually completed every
page but missed deadlines. At 16 producers and 10 us, one, two and
four consumers lost 2,317, 819 and 1,121 pages. Neither more threads
nor more space alone guarantees service. These are short, synthetic
brackets. No sustained or SQL threshold follows.

At 16 producers and 50 us the fixed reference lost 1,032 pages.
The 7d.2 closed-loop reference and candidate used different arrivals.
The 31.25% and 100% candidate coverage observations are not a paired
improvement. Only the scheduled run specifies 20,000 requests/s.

### Scan pressure

At depth 16 each outcome column gives requests / examined slots /
failed atomic claims / skipped busy slots. Width counts are matches
out of 128 requests each. A full unsuccessful pass always examines
512 slots, unwinding any partial claim.

| Gap us | Scan | Refused | Accepted | Reserve us | Width 1 | Width 16 |
|---:|---|---|---|---|---:|---:|
| 10 | exact | 93/47616/47577/0 | 1955/42221/25632/0 | 0.4/5.1/9.6 | 124 | 123 |
| 10 | check | 149/76288/0/76237 | 1899/32900/4/16790 | 0.3/1.8/2.8 | 120 | 118 |
| 2 | exact | 904/462848/460846/0 | 1144/327438/318614/0 | 9.3/14.3/16.2 | 93 | 51 |
| 2 | check | 1176/602112/106/600091 | 872/234232/111/227663 | 1.8/3.1/3.7 | 77 | 33 |

The locked normal runs at depth 16 incurred 174 failed claims
across 10,240 offers. In the 2 us stress run alone, 779,460 atomic
claims failed. The precheck reduced this to 217 but more requests
were refused. This is compatible with a faster producer overwhelming
service. The unequal completions prevent attributing a speedup.
The scan is expensive under saturation and barely exercised beyond
the requested width in normal operation. Wider reads and individual
producers still suffer disproportionately under overload.

## PostgreSQL result

Build only on a fresh unpacking of the [pinned 19.0 source](../docs/decisions/0021-live-shadow-review.md#where-an-owned-copy-would-have-to-start).
Use the compiler prerequisites and exact configure flags from
[the stock build](../bench/observer/build.sh). From the repository
root with an absolute, new Linux scratch directory in `out` and
the verified tar.bz2 in `archive`, run the following. Preserve the
private packet. It contains executable code and must never be supplied
by a peer or an untrusted source.

```bash
set -euo pipefail
repo="$PWD"
mkdir "$out"
cd "$out"
echo "a89fd70efbad6a08c7dbed8d4872e3af30170d9e5ca9dc7906523be95b4e692d  $archive" | sha256sum -c -
tar -xjf "$archive"
cd postgresql-19.0
./configure --prefix=/var/lib/postgresql/local --without-icu --without-readline --without-zlib CFLAGS=-O2
make -j4
make DESTDIR="$out/stock" install
python3 "$repo/bench/observer/window_probe.py" .
make -C src/backend -j4
cp src/backend/postgres "$out/stock/var/lib/postgresql/local/bin/window"
cd "$out/stock/var/lib/postgresql"
sha256sum local/bin/{postgres,window} > builds
test ! -e "$repo/runs/window.tar"
tar -cf "$repo/runs/window.tar" local builds
```

Local SHA-256 values were
`793ca5d2f492672ceb7fc00141ab87a2797eab02e32172893d054938a093b55f`
for stock and `b4288a75ea42107adf9ab5fd8caf75cb387c90b03e7d18419adb8afab965c3bb`
for the separate diagnostic. Stock matched the [earlier build](observer-results.md).
On a clean checkout with the pinned local Docker image and idle slot,
use new output directories. Each command creates and removes its own
network-disabled container. Pass only the locally reviewed packet.

```sh
python -m lab.window_probe runs/window-sync runs/window.tar sync
python -m lab.window_review runs/window-sync
python -m lab.window_probe runs/window-worker runs/window.tar worker
python -m lab.window_review runs/window-worker
python -m lab.window_probe runs/window-lock runs/window.tar lock
python -m lab.window_review runs/window-lock --lock lock
python -m lab.window_probe runs/window-rowlock runs/window.tar rowlock
python -m lab.window_review runs/window-rowlock --lock rowlock
```

### Verification window

Both diagnostic cells ran at `098ef2d`. The two independent reviews
at `a4052fd` produced identical LF reports across Windows and ARM64
macOS, SHA-256
`f9fddafe665d7d385437b4fe9a1e530d10edfc5288ad638a8fcb0893caf71b9f`
for sync and
`7a3a81473729a3e5691358863bfeaaadd3d7162ad9d92f5d8d76c55436547959`
for worker. Each boot had a fresh mapping or no observer. A 256 KiB
mapping holds a header and at most 4,095 metadata records. It is
opened and initialized before fork. The callback writes bounded scalar
records, with no page payload, allocation, file calls, peer or waits.
This remains a Linux diagnostic. Page faults and critical-section cost
are unqualified.

| Cold case | Sync / worker eligible pages | Observation |
|---|---:|---|
| Stock and off | No events | Each scan returned 8,750,175,000 |
| Enabled | 222 / 222 | 18 generations of one handle per boot, 480 events |
| One short result | 222 / 222 | One missing tail block retried, 19 ranges |
| Injected I/O error | 1 / 1 | Two unread offsets, SQLSTATE 58030 |
| Cancel / terminate | 1 / 3 each | SQLSTATE 57014 / 57P01 respectively |
| Checksum failure | 0 / 0 | SQLSTATE XX001 |
| Ignore failure | 221 / 221 | SQL sum unchanged despite rejected block zero |
| Zero damaged page | 221 / 221 | SQL sum fell to 8,749,995,443 as expected |

Eligibility here is per-page verification metadata only. Every eligible
page in the worker scan was completed by a process other than the owner.
All 222 sync pages completed in the owner. Each window had matching
physical identity, I/O in progress and a clean, invalid buffer before
release. Final status followed release. The cancellation exercises
interrupted a sleeping reader during a scan, not the critical section.
Normal backend termination is distinct from a hard process crash.
The server remained usable. No evidence proves a crashed publisher
can safely seal shared bytes.

### Source challenges

On both engines the unfrozen single page changed after read-only SQL
and checkpoint. After freeze the same read left identical bytes.
A rolled-back update changed them again while the sum stayed 35,350.
After an additional aborted update and immediate stop, restart
returned the same sum and the snapshot hash stayed unchanged. That
specific recovery does not guarantee immutability. Rewrite and
truncate changed file identities. Refill reused block zero of the
truncated relation. Removing file write permission denied even a
plain read on both engines.

A dedicated SHARE holder at `36569c6` blocked UPDATE, TRUNCATE, VACUUM
and VACUUM FULL with 55P03 on both heaps. The plain page still
changed. The frozen page stayed identical. At `7d34ccd` all four
challenges also timed out under each of two locks on fresh frozen
heaps. A concurrent SELECT FOR UPDATE succeeded under SHARE and
changed the page despite rollback. EXCLUSIVE blocked the row lock,
allowed the ordinary read and left the page unchanged. After each
holder was terminated the lock disappeared. A subsequent update
after restart raised the sum to 35,351. Both reviewers reproduced
all four observations at `d013f76`. No in-flight invalidation was
enforced. See the [decision](../docs/decisions/0022-scheduled-admission.md).
