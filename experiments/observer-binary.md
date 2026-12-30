# 7b.1 · Fixed-width capture

[Registration](observer-quiet.md) · [Stock controls](observer-quiet-results.md)
· [Integration boundary](../docs/decisions/0016-range-observer.md)

This is a correctness experiment. The stock stability gate failed. The
runner rejects candidate timing, including a binary packet supplied to
the historical text runner. PostgreSQL still serves every request.

## Result

**Correctness passed on these four fixtures.** The server built at
`9aa29ef` and the evaluator at `3f44c40` used the same compiler, flags,
extensions and source as the text study. The unmodified server matched
its reference digest. An initial build stopped before generating the
parser because Bison could not find M4. A fresh build used the explicit
tool path below. No database trial was repeated.

| Method | KiB | Records | Matched pairs | Fault markers | Pages replayed | Cold scan completions by another process |
|---|---:|---:|---:|---:|---:|---:|
| sync | 8 | 1,420 | 709 | 2 | 692 | 0 / 222 |
| sync | 128 | 275 | 136 | 3 | 1,138 | 0 / 18 |
| worker | 8 | 1,420 | 709 | 2 | 692 | 218 / 222 |
| worker | 128 | 275 | 136 | 3 | 1,138 | 18 / 18 |

Across 32 streams, all 3,390 tickets reconciled with 1,690 matched
requests and 10 fault markers. Zero requests remained unresolved.
Each point lookup returned 294 and each aggregate returned 8,750,175,000.
Cold executions covered three point blocks and all 222 scan blocks.
Warm hits remained invisible. The two wide cells handled partial reads
and retries. All four cells recovered after errors and cancellation.
The Rust reader replayed 3,660 pages, including recovery and repeated
reads. This series excludes timing members, so its totals have a
different denominator from the original text study.

Two offline runs reproduced the entire output byte for byte. A separate
word-by-word check of the raw traces matched the counters, request
identities, fault targets and page totals. In the 8 KiB worker cell,
15 adjacent tickets appeared in decreasing order within their streams.
This is consistent with writers reserving a ticket before a concurrent
append. Sorting by ticket would change the observed order.

This verifies the binary format on the registered workload. It does
not show that the candidate is cheaper, justify a change of default
or qualify forwarding. A future study needs stable stock pairs and a
workload that continues reaching the instrumented path.

## What changes

The disposable PostgreSQL 19.0 build keeps the original injection sites,
filters, request identifiers and completion handling. Instead of formatting
each event for the server log it appends one fixed-width record to a
separate file. A shared counter is mapped on first use by each writer.
It counts attempted records before the append, including fault markers.
An increment and a write have costs of their own. No speedup is assumed.

Use one private trace file and one four-byte little-endian counter per
observed server restart. Only the harness writes ASCII phase boundaries
of the form `STEP cold` followed by LF. At each record boundary read either
a complete step line or exactly 64 bytes. Never split binary payloads at
line breaks. Version A1 uses the following little-endian layout.

| Byte offset | Encoding | Field |
|---:|---|---|
| 0 | two ASCII bytes | A1 |
| 2 | one ASCII byte | B (begin), F (fault) or E (end) |
| 3 | one ASCII byte | A (handle), S (sync) or P (prefetch) |
| 4, 8 | signed 32-bit | Owner and slot |
| 12 | unsigned 64-bit | Handle generation or serial |
| 20 | signed 32-bit | Writer PID |
| 24, 28, 32 | unsigned 32-bit | Tablespace, database and relation |
| 36 | signed 32-bit | Fork |
| 40, 44 | unsigned 32-bit | First block and requested blocks |
| 48, 52, 56 | signed 32-bit | Status, completed blocks and raw result |
| 60 | unsigned 32-bit | Attempt ticket, starting at one |

Tickets must cover the interval from one through the independent count
exactly once. Two writers can append in a different order than they
reserve tickets. Replay in file order. A lost pair can preserve valid
begin/end matching but still fails the count check. A missing callback
before reservation is invisible to this counter. Retain the independent
SQL plan checks and fault cases. No record includes page contents.

## Reproduce

Use the [original Linux build environment](observer-results.md#reproduce),
the same verified source archive and a new directory. The source and
license are unchanged. Where the GNU toolchain is installed privately,
set `M4` to the absolute GNU M4 executable and `BISON_PKGDATADIR` to
the Bison package data directory as well as extending PATH. Run the
first command under Linux. With WSL copy only the verified build packet
to the controller. Use the original local text journal as the reference
and an isolated local Docker engine with the pinned image already present.
Review all code before executing a build packet.

```sh
bash bench/observer/build.sh runs/postgresql-19.0.tar.bz2 runs/binary-build --binary
cargo build --locked --release -p andar-core --example frozen
python -m lab.capture runs/capture runs/journal --run runs/binary-build/binary.tar
python -m lab.capture runs/capture runs/journal
```

The stock executable must match the text journal byte for byte. Run the
last command twice offline and compare the complete output. The same
[correctness criteria](observer-study.md#correctness) apply to all four
cells. The injected partial read starts at heap block 1, the first
combined range of both original 128 KiB scans. Retain interrupted and
rejected attempts. No production cluster, private evidence or executable
belongs in Git.
