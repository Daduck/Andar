# Frozen PostgreSQL pages and read visibility

## 7a · Verified offline subset

Two fresh PostgreSQL 19.0 clusters ran the [registered fixture](io-study.md#independent-postgresql-work)
at `b1f0d23`. Each had one 50,000-row heap and its integer primary
index. Both returned 294 for key 42 and 8,750,175,000 for the sum.
Each cluster used a separate system identifier. Neither was an existing
installation. Every export followed a clean shutdown and a successful
cluster checksum check. The exporter compared source files with the
copies before discarding the container.

| I/O method | Heap | Index | Free space | Visibility | Payload pages | Mismatches after reopen |
|---|---:|---:|---:|---:|---:|---:|
| sync | 222 | 139 | 3 | 1 | 365 | 0 |
| worker | 222 | 139 | 3 | 1 | 365 | 0 |

The private manifest records cluster ID, relation paths, fork offsets
and file hashes. Its digest supplies a 64-bit generation tag. Archive
and snapshot digests are retained separately. Concatenate heap main,
free space, visibility, then index forks in the same suffix order.
Pack the result into v1 halves of 183 records. Check the last zero
padding slot but exclude it from the exported PostgreSQL page count.
This mapping is private to the fixture. The v1 dataset numbers are
not PostgreSQL OIDs. Reject additional segments and unknown forks.

The Rust Snapshot reader matched every original byte on creation and
in a second process. Six negative tests on copies rejected the wrong
generation, truncation, surplus snapshot bytes, a corrupt page, a
changed original and a missing source page. Offline replay reproduced
the same receipts for both generations.

This verifies a test relation and its index. There are no system
catalogs, WAL, transactions, SQL execution or restore facilities in
the snapshot. PostgreSQL still serves every live answer.

## Page residence

Each server started with no observed fixture blocks before its first
lookup or scan. Both methods gave the same observations.

| Query | Pass | Plan reads | Plan hits | Resident main-fork blocks |
|---|---|---:|---:|---:|
| Point | Cold | 3 | 0 | 4 |
| Point | Warm | 0 | 3 | 4 |
| Scan | Cold | 222 | 0 | 223 |
| Scan | Warm | 0 | 222 | 223 |

The Rust reader replayed 454 observed positions per generation,
covering 225 distinct main-fork blocks. They come from four sorted
[pg_buffercache](https://www.postgresql.org/docs/19/pgbuffercache.html)
samples. They cannot establish order, repeated accesses between samples,
completion or every invisible shared-buffer hit. This check is not a
shadow read. No live page was copied into the reader.

## Checked cache replay

The [offline LRU control](frozen-cache.md) at `dd21edc` ran twice
in new processes for each budget and each pinned generation. Both
generations yielded the following observations on Windows x86-64.

| Reader cap | Allocated bytes | Slots | Observations | Hits | Source reads |
|---|---:|---:|---:|---:|---:|
| 1 MiB | 1,046,799 | 111 | 454 | 5 | 449 |
| 4 MiB | 4,186,620 | 492 | 454 | 229 | 225 |

Every hit and miss matched a Python LRU given the usable slots. Every
returned page matched the frozen source, including hits. All 229 repeat
observations hit at 4 MiB. The trace is an ordered list of residency
samples. It cannot estimate a real query hit rate or predict a useful
cache budget for an application.

A separate cross-check at `38b83c0` reopened both exports on native
Windows and Linux under WSL2 on the same x86-64 host. All page and
rejection checks passed again. The two JSON summaries matched except
for the final CRLF versus LF. With LF termination their SHA-256 was
`537945cdec8e19bf81e8dace609861e15a3fec0af612cd579f2bb9cff23f5f5e`.
This verifies cross-OS interpretation of the same files. Independent
ARM64 reproduction remains open.

## 7b · Partial evidence

The [initial experiment](visibility-study.md) at `e6df475` and
[prepared control](visibility-prepared.md) at `e150398` ran four
more disposable containers. Each row below occurred under both sync
and worker. Limits are KiB. Backend counters come from
[pg_stat_get_backend_io](https://www.postgresql.org/docs/19/monitoring-stats.html)
for relation I/O. Backend blocks are read bytes divided by 8,192.

| Cold query | Limit | Root blocks | Original calls | Original blocks | Prepared calls | Prepared blocks |
|---|---:|---:|---:|---:|---:|---:|
| Point | 8 | 3 | 26 | 26 | 3 | 3 |
| Point | 128 | 3 | 26 | 26 | 3 | 3 |
| Scan | 8 | 222 | 242 | 242 | 222 | 222 |
| Scan | 128 | 222 | 38 | 242 | 18 | 222 |

* All eight original cold intervals failed attribution. The plan's
  planning section accounted for 14 point or 11 scan reads. Nine blocks
  per interval remained unexplained after adding those counts.
* All eight prepared cold intervals matched the original execution
  block count and the backend byte count. One scan changed from 222 to
  18 reported operations with identical bytes. That does not establish
  the identities or lengths of the individual operations.
* Every no-query interval had zero change. Both warm executions in all
  16 cells showed zero reads, with three point or 222 scan hits. Here
  cold means a fresh PostgreSQL buffer pool. The OS cache was uncontrolled.
* Both studies reproduced their projections twice from the retained
  JSON documents. Keep the failed intervals. Preplanning is an explicit
  diagnostic control and cannot represent all application traffic.

## Next observation boundary

The pinned [storage manager](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/smgr/smgr.c#L673-L722)
dispatches synchronous ranges through smgrreadv and asynchronous ones
through smgrstartreadv. The [buffer manager](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/buffer/bufmgr.c#L1970-L2025)
also has caller-side completion handling. An observer must map requests
and completions separately. Recording only entry, counting operations
or sampling residency fails the coverage requirement.

Next register a disposable instrumented test build against the same
source without instrumentation. Include sync and worker, both combining
limits, short completion, retry, failure and cancellation. Record a
local request ID, backend, database, tablespace, relation file number,
fork, first block, requested length, completed length, outcome and
generation. Account for dropped events separately. Compare the prepared
cold and warm cases here and preserve original planning intervals.
Replay eligible pages against a fixed generation. Measure observer
overhead and establish coverage before 7c. No adapter is authorized by
an aggregate match.

## Reproduce

Use the local pinned [SQL image](../bench/postgres/README.md) and a
clean checkout. One foreground job at a time. Use fresh output roots.

```sh
cargo build --locked --release -p andar-core --example frozen
python -m lab.frozen runs/pages --run
python -m lab.frozen runs/pages
python -m lab.frozen runs/pages --cache
python -m lab.visibility runs/original --run
python -m lab.visibility runs/original
python -m lab.visibility runs/prepared --prepared --run
python -m lab.visibility runs/prepared --prepared
```

The commands without `--run` need no running server. Keep the private
archives, relation maps and replay inputs under runs. Export only the
[reviewed dashboard projections](../docs/progress-website.md#research-dashboard).
