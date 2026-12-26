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

## Planned pressure control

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

The [integration checks](../../docs/decisions/0003-tiered-roadmap.md#postgresql-integration)
cover frozen exports, observation coverage and shadow reads. These are
separate from the stock-server control.
