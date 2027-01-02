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
