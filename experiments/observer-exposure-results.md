# 7b.2 · Sustained reads, unstable timing

**Decision.** Keep [7c on hold](../docs/decisions/0016-range-observer.md).
All 1,536 measured stock scans reached the read path, but only 18 of 24
pairs met the 5% stability limit. No candidate timing was run. Binary
capture remains diagnostic. Neither shared reads nor cache evictions
establish physical storage traffic.

## Stock results

The [protocol](observer-exposure.md) was committed at f9afb08 and the
warm control sizing clarified at f6b3cf1 before measurement. Revision
95d3272 ran PostgreSQL 19.0 on the original controller. Both profiles
used 400,000 rows, 1,770 heap blocks and 2 MiB of shared buffers. Each
number is the absolute percent change from the first of two unmodified
runs. All 24 pairs matched work. No pair was discarded.

| Method | Limit KiB | Profile | Pair 1 | Pair 2 | Pair 3 | Passed |
|---|---:|---|---:|---:|---:|---:|
| sync | 8 | stream | 5.56% | 1.63% | 6.94% | 1/3 |
| sync | 8 | cold | 3.83% | 7.27% | 2.24% | 2/3 |
| sync | 128 | stream | 3.43% | 2.04% | 4.74% | 3/3 |
| sync | 128 | cold | 16.08% | 1.97% | 5.54% | 1/3 |
| worker | 8 | stream | 3.13% | 0.56% | 0.91% | 3/3 |
| worker | 8 | cold | 0.43% | 2.51% | 1.00% | 3/3 |
| worker | 128 | stream | 0.94% | 3.54% | 2.65% | 3/3 |
| worker | 128 | cold | 2.13% | 0.46% | 5.34% | 2/3 |

Stream scans read 1,546–1,738 shared blocks. Every cold scan read all
1,770. Evicting the table before each measured execution gave exact
exposure but four of its twelve pairs failed, versus two for stream.
The study does not identify a cause of timing variation. Recalculating
the microsecond sums from raw plans using decimal arithmetic confirmed
every difference and decision.

## Separate untimed binary checks

| Method | Limit KiB | Records | Operation pairs | Fault markers | Pages replayed |
|---|---:|---:|---:|---:|---:|
| sync | 8 | 238,128 | 119,063 | 2 | 119,046 |
| sync | 128 | 228,655 | 114,326 | 3 | 122,588 |
| worker | 8 | 238,128 | 119,063 | 2 | 119,046 |
| worker | 128 | 228,655 | 114,326 | 3 | 122,588 |

All 933,566 records reconciled. The 466,778 operations include planning,
warmup, answer and recovery work. Both partial reads retried, all four
errors and all four cancellations recovered. The reader verified 483,268
page completions. A second decoder counted tickets, endings, markers and
completed blocks from the raw words. It found 17 adjacent decreases in
ticket order, all on the worker path. Replay uses append order.

**Post-study finding.** Both 128 KiB cells combined reads in the 64 MiB
correctness control (114 operations for 1,770 cold pages). With 2 MiB,
every observed request in the 32 measured passes per profile was one
page, even at the higher limit. Each method completed 50,243 stream
and 56,640 cold requests at that limit. The configured maximum alone
does not establish coverage of multi-page operations. Before more timing,
register a separate untimed check of actual request widths, working set
and buffer size. Keep the stability limits and require sustained reads.
The [subsequent study](observer-widths.md) found a suitable million-row
fixture and preserved this failed control.

## Independent controls

A second physical host ran the same synthetic SQL and scan checks in a
disposable PostgreSQL 19.0 container in its dedicated Linux guest. It
used two CPUs and 1 GiB, with no network or swap. Each profile had one
warmup and 32 further scans per cell. All 256 checks passed. Stream
read 1,546–1,738 blocks, cold always read 1,770. The two profiles shared
a server in each cell. The guest returned a verified log and shut down
automatically. This was an untimed SQL check without the custom binary.
The [full pressure limits](../bench/postgres/README.md) still apply.

An ARM64 Mac independently built the Rust reader and evaluated both
sets of synthetic journals offline. All 22 Rust and 19 targeted Python
tests passed. Both reports matched the controller after normalizing
the final CRLF to LF. The first transfer omitted a Rust policy source
and failed before replay. The complete package passed. No host timings
were combined.

## Reproduce

Use the [7b.1 binary build and its local journal](observer-binary.md#reproduce).
Run from a clean checkout with the same reviewed binary packet and local
image. Use new directories. Only the two commands with `--run` launch
containers. Repeat the two offline commands and compare complete reports.
Both reports reproduced twice on the controller.

```sh
cargo build --locked --release -p andar-core --example frozen
python -m lab.exposure stock runs/stock runs/capture --run runs/binary-build/binary.tar
python -m lab.exposure check runs/check runs/capture --run runs/binary-build/binary.tar
python -m lab.exposure stock runs/stock runs/capture
python -m lab.exposure check runs/check runs/capture
```
