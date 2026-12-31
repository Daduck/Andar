# 7b.2 · When does PostgreSQL need a read result?

## Before capture

The [single-I/O control](observer-reads.md#control-result) had matching
ordered reference ranges and no overlap. Stock CPU still rose in all
eight pairs. The old plans omit IO statistics. A disposable local
smoke test confirmed the pinned server emits them and suggested a
large difference in waits. Its two scans had different page counts.
Exclude that smoke test from all comparisons.

**Hypothesis.** With one request in flight, PostgreSQL can process
other buffers before it needs that request. At 128 versus 24 KiB,
expect less prefetch distance, more requests needing a wait when
consumed, more voluntary backend switches and higher total CPU.

Repeat the [serial matrix](observer-reads.md#single-io-control) on one
new guest boot. Retain the original packet, preflight, fresh servers,
two CPUs and 512 MiB per container, 900 seconds and 128 MiB of output
per cell. Four reference cells, four stock cells, 24 ordered pairs,
32 scans per member after warmup. No retries, SQL timing, forwarding
or setting changes. Add only IO reporting to stock EXPLAIN. Require
each stock scan's I/O count to equal the separate completion count,
its reported mean size to agree with pages per request to rounding
precision and its reported in-progress average to be one. Keep the
independent endpoint recount, host transcript, two guest replays
and ARM64 verification. Stop on lost or inconsistent evidence.

Primary comparison, 128 against 24 KiB. Within a pair sum I/O waits
and requests across scans, use the mean of the per-scan average
prefetch distances and sum scheduled CPU across backend and workers.
Require all four conditions together in at least three of four pairs
in **each** profile over scans 1–32.

* Wait fraction rises by at least 40 percentage points.
* Average prefetch distance falls by at least one buffer.
* Backend voluntary switches increase.
* Total CPU rises by at least 5%.

Report scans 1–8 and 9–32 separately and keep the other limit steps
as secondary evidence. A pass establishes association only. A wait
decision can race with completion. It cannot count actual sleeps,
wakeups or device operations. Check that distinction independently
before interpreting the mechanism.
