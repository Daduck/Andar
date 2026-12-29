# 7b · PostgreSQL read ranges and their cost

**Decision.** The observer explained the declared read paths on this
fixture. It failed the [timing criteria](observer-study.md). Use it for
diagnosis only. PostgreSQL still supplies every answer. See
[decision 0016](../docs/decisions/0016-range-observer.md).

## Coverage

Four new clusters at `7df47af` each ran the [7a workload](frozen-results.md).
All reported 294 for the point lookup and 8,750,175,000 for the sum.
The point execution read two index pages and heap block 0 in three
operations. Each scan covered heap blocks 0 through 221 exactly once.
The warm executions hit 3 and 222 blocks inside shared buffers. None
of those hits reached the storage observer.

| Method | Limit KiB | Cold scan operations | Multi-page | Completed in another process | All paired operations | Replayed pages |
|---|---:|---:|---:|---:|---:|---:|
| sync | 8 | 222 | 0 | 0 | 5,374 | 5,357 |
| sync | 128 | 18 | 17 | 0 | 4,801 | 5,803 |
| worker | 8 | 222 | 0 | 219 | 5,374 | 5,357 |
| worker | 128 | 18 | 17 | 18 | 4,801 | 5,803 |

The last two columns include planning, injection and recovery, extra
answer checks and all instrumented cost trials. Of 20,350 pairs, 64
were advisory prefetch requests and four ended in error. Neither group
returned pages. All 64 explicit synchronous prewarm reads completed.
The remaining requests include demand and read-ahead. An observed
completion cannot establish whether a caller consumed that page.
Cross-process counts may vary. All point requests completed locally.

* Zero unmatched starts, unmatched completions or duplicate identities
  in accepted journals. Match by restart, path, owner, handle and
  generation, verify locator, fork, block and length. Preserve completion
  order. Concurrent requests need not finish in submission order.
  A file append orders observations, not physical device activity.
* In both wide trials a two-page read reported one completed page.
  PostgreSQL recovered the missing tail once and returned the right sum.
  All four injected errors reached the client as `58030`. In each of four
  timeout trials the delayed read completed but SQL returned `57014`.
  Ten subsequent restart scans passed. Faults modify the reported
  outcome or delay processing after a successful read. They provide no
  evidence about an actual failing device.
* The four exports kept their original bytes after clean shutdown.
  Reopen and replay checked all 22,320 page occurrences (225 distinct
  pages per generation) against the frozen bytes. Each generation also
  passed six rejection checks. Two independent offline reviews agreed.
  The replay reconstructs addresses and compares the Rust reader with
  the export. No live PostgreSQL buffer bytes were copied by the observer.
  Between-checkpoint changes that revert before shutdown, writes,
  rewrites, concurrent clients, other relations, other forks, other
  I/O methods and crashes remain outside this evidence.

### Audit correction

The first audit stopped after collecting sync at 8 KiB. Planning read
the primary index metapage before the first timed series warmup scan.
It belongs to planning and lies outside the 222 executor reads.
The revised audit at `e45c5f3` requires exactly this extra first page in
each observed warmup and retains it in replay. The remaining three cells
ran from the original clean checkout with the same payload. No collected
pair was repeated or removed. The other preparation controls isolate
the same page explicitly before cold execution. See the [original and
prepared intervals](frozen-results.md).

## Paired cost

Eight execution times per member after warmup. Each measured member
reported 710 reads and 1,066 shared hits. Signed percentages use
100 × (stock − observed) / stock. Positive favors the observer. A/A
is absolute variation between two stock members. Quartiles are inclusive.

| Method | KiB | A/A % | Five changes % | Median [Q1, Q3] % | Decision |
|---|---:|---:|---|---|---|
| sync | 8 | 8.31 | −7.18, −17.57, +2.47, −4.51, −15.81 | −7.18 [−15.81, −4.51] | Inconclusive |
| sync | 128 | 4.24 | −1.26, −18.44, −15.17, −9.99, −9.63 | −9.99 [−15.17, −9.63] | Diagnostic only |
| worker | 8 | 9.25 | −12.23, −23.32, −5.05, −19.03, −7.81 | −12.23 [−19.03, −7.81] | Inconclusive |
| worker | 128 | 9.32 | −4.60, −10.41, −16.12, −17.68, −4.58 | −10.41 [−16.12, −4.60] | Inconclusive |

Three A/A controls exceeded 5%. The remaining median loss exceeded 5%
and its lower quartile fell below −10%. Width alone does not establish
the cause. These are execution times on a small in-guest workload with
logging. Do not extrapolate to uninstrumented application latency.

## Offline reuse

The [separate follow-up](observer-reuse.md) at `8729df5` replayed the
20 observed scan members in isolation. After 222 compulsory misses,
all five members in each of the four cells had identical totals.

| Budget | Slots | Allocated bytes | Five hits out of 710 | Misses per member |
|---|---:|---:|---|---:|
| 1 MiB | 111 | 1,046,799 | 110, 110, 110, 110, 110 | 600 |
| 4 MiB | 492 | 4,186,620 | 710, 710, 710, 710, 710 | 0 |

All histories matched the independent LRU twice. The smaller budget
hit 15.49% of the remaining reads. The larger one holds the entire
heap. This gives no estimate of savings on a larger working set or
of the cost of forwarding requests. Keep the existing defaults.

## Reproduce

Use a clean checkout, a Linux x86-64 build environment and the local
[pinned image](../bench/postgres/README.md) for runtime only. The study
used Ubuntu 24.04 under WSL2, GCC 13.3.0, GNU Make 4.3, flex 2.6.4,
Bison 3.8.2, GNU M4 1.4.19 and Python 3.12.3. The build tools came
from Ubuntu packages. GCC, Make, Bison and M4 use GPLv3 or later with
the applicable runtime or parser exceptions. Flex uses a BSD-style
license and Python the PSF license. The server and both extensions
come from the official [19.0 archive](https://ftp.postgresql.org/pub/source/v19.0/)
under the [PostgreSQL License](https://www.postgresql.org/about/licence/).
No server binaries or third-party sources are checked in.

Download the archive to a private runs directory. Use a fresh Linux
output path with no spaces. The script checks the registered SHA-256,
builds the original server first and stages both under a private root.
It compiles with `-O2` and disables ICU, readline and zlib. The original
run used these steps manually. The local executable fingerprints were
`793ca5d2f492672ceb7fc00141ab87a2797eab02e32172893d054938a093b55f`
and `b259d0377a65db38c1033c4dd49c249f8836ce9dc3ddf885175f8c28793cc5b1`.
Compiler settings and build paths can change these digests.

```sh
bash bench/observer/build.sh runs/postgresql-19.0.tar.bz2 runs/pg-build
cargo build --locked --release -p andar-core --example frozen
python -m lab.observer runs/journal --run runs/pg-build/observer.tar
python -m lab.observer runs/journal
python -m lab.observer runs/journal --reuse
```

With WSL, copy only the resulting local tar to the native checkout
for the Python steps and build the Rust example there. Pass only a
reviewed local build to `--run`. It supplies executable code. Preserve
all outputs under runs. For offline reconciliation repeat the last
two commands without Docker. Keep paths, build packets, identifiers
and raw journals private. Only publish reviewed [numerical views](../docs/progress-website.md#research-dashboard).
