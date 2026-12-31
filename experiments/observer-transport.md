# Frozen range transport · offline preparation for 7c and 7d

The [observer decision](../docs/decisions/0016-range-observer.md)
still governs live work. No PostgreSQL forwarding, live page reader,
service, connection string, mutable files or production traffic here.

Before replay, test whether the Rust reader can serve the completed
parts of every eligible range in the [mapped capture](observer-placement.md#bounded-mapped-observer-before-capture)
to a separate process over a private byte stream. One snapshot
generation per process. Use a connected Unix socket pair where
available and anonymous stdio pipes on Windows. Do not bind a port
or expose a filesystem socket. Depth one, 4 MiB reader budget, at
most 16 pages per frame, one replay of all four verified synthetic
journals on each architecture. No cross-host timing or pass-through
cost inference.

Require all observed requests accounted for, including planning,
faults and recovery. Advice and failed reads return no pages.
Compare every completed byte to the clean export. Track short
completions and subsequent retry ranges, cancellation, stale
generations, ineligible requests, missing responses, failed I/O,
fallbacks and mismatches separately. Reject malformed or incomplete
protocol input, changed source identities, counter gaps, missing
observations and byte mismatches. Exercise stale and out-of-bounds
requests, corrupted bytes and disconnects without using returned
data to answer SQL.

A passing result can validate the transport and comparison code only.
In particular the export is the comparison oracle. A live shadow
study would have to compare bytes actually returned by PostgreSQL
and account for generation changes during each request. Require
the stock, cost and adapter gates before connecting to a database.
