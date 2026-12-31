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
