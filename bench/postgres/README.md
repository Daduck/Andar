# Isolated PostgreSQL control

With Python 3.10+ and local Docker (Linux containers), run
`python bench/postgres/run.py runs/sql --seconds 5` from the checkout.
The pinned official image contains Debian PostgreSQL 19.0-2.pgdg13+1 on amd64
(upstream REL_19_0, 5c839a2a08b9b87a349be97371fac6c5a2873b10, PostgreSQL License).
The package build is identified by image digest and pg_config output. No server
code is distributed here. Start a new series on any image change.

The container has no network, published ports, host mounts or external database
credentials. It creates a fresh cluster, uses a local socket and removes its
anonymous volume on exit. All tools run inside it. Inspect trial.log for the
build, effective settings, deterministic answer, plans, counts, failure totals,
relation I/O deltas and cgroup snapshots where supported. Reject any failed
transactions. The scan must execute and touch shared buffers. It can fit in RAM.

Compare one and eight active clients, each group targeting 2,000 total requests/s,
first alone and then with a single unthrottled report client. Each trial has a
separate one-second warmup, scan and one-second pauses before and after timing.
pgbench schedules arrivals with seed 42. Processes start independently so
overlap is approximate. Deltas include monitoring and background work. This
short functional control cannot estimate an engine benefit or host disk reads.

## Dedicated Linux guest smoke test

The guest ran the pinned PostgreSQL 19.0 fixture and trial scripts from
`68d4493` with the same five-second trials, seed and offered rate. The
disposable container had two CPUs, a 1 GiB memory limit and no swap,
network or host mounts. It used the image's postgres user. The host
retrieved the complete trial log and checked it against the guest's
SHA-256. The script, source revision and image digest also matched.

| Lookup clients | Concurrent scan | Lookups completed | Scans completed | Failures |
|---:|:---:|---:|---:|---:|
| 1 | No | 9,959 | 0 | 0 |
| 1 | Yes | 9,958 | 153 | 0 |
| 8 | No | 9,908 | 0 | 0 |
| 8 | Yes | 9,867 | 154 | 0 |

The answer was `294|900000|44550000`. Both plan checks and all four
relation I/O snapshots passed. The guest shut down automatically after
the successful trial. Two earlier attempts stalled during guest checks
before the workload arrived. Both were excluded and retained. Returning
the result as a file worked. This establishes functional SQL support.
The guest has two virtual CPUs and 4 GiB of RAM, below the four CPUs
and 6 GiB required by the pressure harness. Keep that admission check.

## Pressure control

Use the [5a protocol](../../experiments/pressure-study.md) and
[operator procedure](../../experiments/pressure-run.md). The
[two-host results](../../experiments/pressure-results.md) separate
starting residency, report cost and active lookup effects.
The original command above remains a short regression check. The
pressure runner creates a new cluster for each member and replays
compressed pgbench logs offline. Keep the two series separate.

Milestone 5a asks whether the interference measured in the Rust lab also
occurs on unmodified PostgreSQL 19. Run this before committing to an
adapter. The [first control](../../experiments/first-results.md#correctness-and-sql)
showed 4,425 shared hits for the scan. The existing command is a smoke test.

PostgreSQL 19.0 starts the bulk-read ring calculation at 256 KiB and can
increase it based on I/O concurrency and combined read size, subject to
limits. See [GetAccessStrategy](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/buffer/freelist.c#L412-L451).
Record the actual configuration and observed access pattern before
attributing an effect to this strategy.

1. Pin the server and client build, block size, settings and synthetic seed.
   Record shared buffers, I/O method, worker settings, combined read limit,
   effective I/O concurrency, memory cap and storage environment.
2. Compare a resident control with a larger working set under an isolated
   memory cap. Keep the active sequence and offered rate constant. Alternate
   lookups alone and with one reporting client under the [paired protocol](../../experiments/README.md#comparison-protocol).
3. Check SQL results separately from timing. Collect plans, buffer usage,
   relation I/O deltas and isolated device counters where available. Report
   active latency, scan duration, completed transactions and failures.
4. Repeat on an independent host with its own local reference. Preserve a
   negative finding if PostgreSQL already protects the active workload.
   Keep SQL throughput separate from simulated page rates.

### Separate buffer residency from memory pressure

[PlanetScale's memory discussion](https://planetscale.com/blog/high-memory-usage-in-postgres-is-good-actually)
suggests a falsifiable alternative explanation for lower file traffic.
The OS may already serve the extra reads from RAM. A full memory gauge
alone says little about interference with lookup latency.

Use three conditions under a disposable, isolated server. Size the
synthetic working set including indexes, preserve the hot lookup trace
and vary only the reporting footprint between conditions. Keep the
server settings and effective memory cap fixed. Validate residency with
observations after a fixed warmup. If a condition cannot be established,
record it as unverified. Never flush a shared host cache.

| Intended condition | Evidence to seek | Question |
|---|---|---|
| Fits in shared buffers | Repeated accesses dominated by shared hits | Does the scan still cost CPU or queue time? |
| Exceeds shared buffers but fits in available RAM | PostgreSQL reads with little attributable device traffic | Does OS caching absorb the misses? |
| Exceeds the isolated memory budget | Repeated file refaults or stalls with attributable device reads | Do tail latency and completed lookup rate deteriorate under pressure? |

Compare A alone with A plus B within each condition. Keep concurrency,
plans, offered rate and scan cadence visible. Measure recovery after the
scan. Record temp I/O, active sessions, parallelism and
[work memory settings](https://www.postgresql.org/docs/19/runtime-config-resource.html)
to distinguish spills and concurrent allocations from eviction. Record
instrumented plans separately. [EXPLAIN MEMORY](https://www.postgresql.org/docs/19/sql-explain.html)
reports planner memory. It cannot provide a query's peak RSS.

Correlate time-aligned [PostgreSQL I/O](https://www.postgresql.org/docs/19/monitoring-stats.html)
with isolated OS counters. PostgreSQL reads can hit the OS cache. On Linux
capture [cgroup v2](https://docs.kernel.org/admin-guide/cgroup-v2.html)
memory.current, file and anonymous memory, file refault deltas,
memory.pressure, memory.events and io.stat where supported. Do not add
overlapping categories or sum backend RSS. Use
[proportional resident size](https://docs.kernel.org/filesystems/proc.html)
for sampled process attribution where available. Keep missing counters
unknown. Stop on OOM or unsafe pressure. Preserve the affected trials
as exclusions. A lower RSS alone cannot qualify a policy.

The [integration checks](../../docs/decisions/0003-tiered-roadmap.md#postgresql-integration)
cover frozen exports, observation coverage and shadow reads. These are
separate from the stock-server control.

## Offline fixture checks

The [7a and 7b instructions](../../experiments/frozen-results.md#reproduce)
use the pinned local image in fresh network-disabled containers. Only
the synthetic test relation and its index are exported after shutdown.
The visibility study collects counters and plans. These checks are
independent of the timing control above.

The [7b source build](../../experiments/observer-results.md#reproduce)
uses the local image only as a runtime for a reviewed PostgreSQL 19.0
build pair. Keep the fault injection binary confined to the synthetic
no-network control. Never install it as a system service.
