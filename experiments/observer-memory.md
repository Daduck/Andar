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
