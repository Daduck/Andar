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

## Frozen replay result

At `3af89b9` both transports returned identical reports. The
Windows controller used anonymous pipes and ARM64 macOS used a
connected Unix socket pair. The comparison normalized the final
Windows line ending only. The SHA-256 including LF was
`39a0bd7646dc7332174330256102df97938348c53e5b01a1322e5fd942cf4abe`.

| Disposition | Requests | Pages compared |
|---|---:|---:|
| Compared completed bytes | 784,074 | 1,202,584 |
| Advice without bytes | 64 | 0 |
| Injected I/O error | 4 | 0 |
| Total observed | 784,142 | 1,202,584 |

Every comparable byte matched. Four cancellations after data transfer
are included in the compared count. Two short completions left one
page each, both covered by later retries. The reader also rejected
four stale and eight out-of-bounds or oversized requests outside the
denominator. No PostgreSQL result depended on the reader. These
journals cannot measure live generation changes, queueing or fallback.

Reproduce from the [mapped capture](observer-placement.md#mapped-correctness-result).

```sh
cargo build --locked --release --example frozen --example shadow
cargo test --locked --example shadow
python3 -m unittest lab.test_shadow
python3 -m lab.shadow runs/mapped runs/capture
```

## Failure isolation before injection

The normal replay stops on an unexpected reply. Before considering a
live adapter, test whether an offline comparator can also distinguish
a stale request from a change **during** the request, an invalid
range, corrupt storage, an unmatched reply, a truncated reply and a
byte mismatch. Keep the primary bytes unchanged. No database or
mutation of an existing snapshot. Never treat a failed comparison
as coverage.

Use two synthetic four-page generations with different contents at
the same offsets. Keep an old reader open across the publication of
the new generation. Simulate publication after a complete request
is sent and before the client consumes its reply. Check both the
generation and a monotonic publication counter to detect an intervening
switch back. Reverse the generations and repeat. Exercise a copied
snapshot with a damaged second page to test rejection of the full
two-page range. Inject truncated and mismatched frames at the client
boundary. A broken stream must be discarded. Check a fresh reader
after each failure. Require the exact expected outcome per case and
zero bytes substituted. Limit each reader to the existing 4 MiB and
one outstanding request. Reproduce the results on the controller
and ARM64 without timings. These controls are outside the measured
request denominator and cannot establish live invalidation safety.

## Failure isolation result

At `6404b74` the controller and ARM64 reproduced all 18 cases, nine
per direction. Two controls matched. Four publication changes were
detected, including the two switches back to the original generation.
The other twelve cases comprised two stale requests, two ineligible
ranges, two failed reads, two mismatched sequence numbers, two
truncated responses and two byte mismatches. Each damaged second
page caused rejection of the full two-page range. All 18 fresh
readers succeeded. The comparator returns a disposition only. No
replacement bytes can reach a caller through that interface.

Rebuild both release examples, then run `python3 -m lab.shadow_faults`.
The LF-terminated report SHA-256 was
`2a11102b2012f708ac07c053b39a8d1c9890cc6261218e7f35b1aed8ec787409`.
Both machines reproduced the full earlier frozen replay after the
protocol checks changed. Publication here is a simulated counter.
A PostgreSQL integration would need its own reliable invalidation
source for updates, rewrites, truncation and reuse of physical pages.
