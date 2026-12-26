# First local results

**Keep the serial scan detector as an experiment.** On the small mixed workload
it reduced simulated source bytes by 20.15% and serial file bytes by 20.40%
against LRU. The result weakened with concurrent requests. Timings are noisy,
and the fixed-slot compression experiment lost.

## Scope and reproduction

Use the [README commands](../README.md) with small, seed 42, Cargo.lock and
Rust 1.101.0 release builds. Simulation was checked at 7ae898d and again after
the report changes. Windows file trials used 81cda99, the separate codec test
72dcf35, and the Linux cross-check 51949b5. SQL used 160f2fe. Use the same
revision when comparing generated reports. No raw runs are required.

The x86-64 host ran Windows 11 with about 62 GiB usable RAM, NTFS and NVMe.
The second environment was Ubuntu 24.04 under WSL2 on the same host with
about 30 GiB visible RAM and a Linux virtual disk. Both used buffered I/O.
The complete snapshot and deterministic simulation artifacts matched byte
for byte across environments, excluding host and build metadata.

## Simulation

Cache size was 4,096 slots with 229,784 additional bytes for modeled state
on this build. The preselected reference uses fewer total mixed bytes among
LRU and CLOCK. All methods completed 100,000 A and 32,768 B requests.

| Policy | Mixed misses | Source bytes | A misses during scan | A misses next 1,000 | Measured rereads |
|---|---:|---:|---:|---:|---:|
| LRU | 52,809 | 432,611,328 | 14,650 | 291 | 12,021 |
| CLOCK | 56,498 | 462,831,616 | 17,629 | 337 | 15,710 |
| Scan-resistant | 42,169 | 345,448,448 | 4,685 | 93 | 1,381 |

Without B, LRU also had 4,685 misses in the middle interval. The candidate
preserved that count during the scan. With a subsequent hot-range shift its
total was 44,158 misses against LRU's 54,199. It tied LRU on A alone
(9,401 misses), uniform lookups (87,509) and scan alone (32,768).
CLOCK did worst on mixed. These results concern this access pattern only.

## Buffered file trials

The 536,870,912-byte payload occupied a 537,395,232-byte file. Windows cached
readers used 33,549,303 bytes including 330,743 bytes for metadata and in-flight
state, leaving 4,055 slots. Each serial count below also matched on WSL2.

| Windows, depth 1 | File reads | File bytes | p50 / p95 / p99 µs | A p99 µs | CPU s | Peak MiB | Requests/s |
|---|---:|---:|---:|---:|---:|---:|---:|
| LRU | 53,002 | 434,616,400 | 0.7 / 14.3 / 25.8 | 23.9 | 0.70 | 46.0 | 185,240 |
| LRU repeat | 53,002 | 434,616,400 | 0.9 / 18.5 / 44.5 | 33.3 | 0.84 | 46.1 | 141,418 |
| Uncached | 132,768 | 1,088,697,600 | 11.5 / 32.6 / 105.6 | 112.0 | 1.84 | 18.0 | 56,551 |
| CLOCK | 56,652 | 464,546,400 | 1.0 / 23.4 / 63.2 | 52.1 | 0.89 | 45.6 | 116,542 |
| Scan-resistant | 42,189 | 345,949,800 | 0.9 / 17.5 / 47.6 | 31.2 | 0.61 | 45.6 | 142,490 |

A p99 rose from 23.9 to 31.2 µs versus the first LRU trial. Throughput also
fell. The repeat alone moved A p99 to 33.3 µs. **The 5% latency and throughput
guardrails are unproven.** No timing winner can be selected from this run.

| Environment and depth | Uncached reads | LRU reads (repeat) | CLOCK reads | Scan-resistant reads |
|---|---:|---:|---:|---:|
| Windows 4 | 132,768 | 52,999 (53,000) | 56,656 | 42,192 |
| Windows 16 | 132,768 | 52,978 (52,978) | 56,619 | 42,189 |
| WSL2 4 | 132,768 | 52,998 (53,003) | 56,652 | 42,401 |
| WSL2 16 | 132,768 | 53,000 (52,996) | 56,642 | 50,623 |

On WSL2 at depth 16 the candidate saved only 4.5% of LRU file reads.
Uncached p99 was 25.3 µs against 286.3 µs for the candidate. A single
cache lock and out-of-order observations are plausible costs. Neither was
isolated. The entire file fits in host RAM and was written and validated
before timing. Device bytes and OS hits are unavailable because neither
run had isolated physical counters. File bytes cannot establish SSD savings.

## Isolated compression test

With the same 32 MiB cap and serial scan-resistant admission, raw slots
held 4,064 pages and required 42,184 file reads. LZ4 had 8,059 slots and
required 71,209 reads (+68.8%). There were 33,065 overflow bypasses. On
Windows, encoding took 0.032 s and decoding 0.236 s. CPU per request went
from roughly 3.9 to 7.9 µs. Both environments agreed on counts. Reject
this fixed 4 KiB layout for this workload. Variable-size storage remains
untested.

## Correctness and SQL

The file test changes a byte in dataset 2, relation 1, block 0. Verification
reports `checksum mismatch at Key { dataset: 2, relation: 1, block: 0 }`.
Other tests cover short reads, generation mismatch, restart, incomplete
trials, pins, failed and interrupted fills.

The [separate SQL control](../bench/postgres/README.md) ran PostgreSQL 19.0
with 8 KiB pages, worker I/O, 2–8 workers, 60 s idle timeout, 100 ms launch
interval, effective I/O concurrency 16 and 128 MiB shared buffers. The oracle
returned 294, 900,000 rows and sum 44,550,000. The scan plan showed 4,425
shared hits. All four five-second trials completed without failed transactions.
Active rates alone and with the report were 1,993 and 1,993 transactions/s
at one client, 1,988 and 1,988 at eight (rounded). The report client
completed about 47 and 53 scans/s. Relation read byte deltas in order were
65,536, 0, 0 and 0. Container read byte counters did not increase. This
memory-resident control does not demonstrate SQL integration or interference
on a constrained server.

## Follow-up questions

At depth 16 the candidate performed 17,855 A file reads under WSL2 and
9,421 on Windows. Both completed 32,768 B reads. This difference motivates
the [order and contention study](README.md#concurrency-diagnosis). It does
not identify the cause. The [stock-server pressure control](../bench/postgres/README.md#planned-pressure-control)
will test whether PostgreSQL experiences similar interference.

Keep these observations as historical evidence. The fixed-order samples
do not meet the later paired timing protocol. The [progress website](../docs/progress-website.md)
keeps these exploratory standalone runs out of campaign totals. The
[paired follow-up](order-results.md) measures the effect of lookup order.
