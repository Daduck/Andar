# 5a | Stock PostgreSQL 19 under a fixed memory cap

## Development budget and hypotheses

Freeze the primary protocol separately after instrument and sizing
pilots. No pilot qualifies a result. Use disposable non-privileged Linux
containers, one foreground measurement per physical group, synthetic
data only and no host mounts, database ports or shared cache resets.
The [SQL control](../bench/postgres/README.md) pins the official server
and client. Each host has at most 24 active hours and 16 GiB including
disposable data and private results. Reserve 2 hours for pilot and
calibration, 10 for three conditions at one and eight clients, 6 for
confirmation and standard settings, 3 for diagnostics and 3 for recovery.
Use at most 4 GiB per container. Start with 1 GiB and 128 MiB of shared
buffers. Stop on OOM, unsafe host pressure or isolation failure. Keep
partial evidence. A missed condition stays unknown.

| Hypothesis | Observation that would support it | Alternative to test |
|---|---|---|
| H1 | Lookup p99 rises during resident scans | CPU contention or scheduling delay without eviction |
| H2 | PostgreSQL reads rise with little charged block I/O | Linux file cache absorbs the reads |
| H3 | Lookup p99 rises or completion rate falls with verified pressure | A scan consumes CPU without displacing active pages |
| H4 | Active hits and lookup performance survive a large scan | Bulk reads recycle a limited set of buffers |
| H5 | Lookup latency remains elevated after the final scan | A brief backlog drains immediately |
| H6 | More memory or a stock setting mitigates the cost | Less reporting work creates an apparent benefit |

Use the same hot key sequence within pairs and vary only the reporting
footprint between primary conditions. Pilot one and eight clients at
2,000 scheduled lookups/s. Test a small, medium and over-budget scan,
then calibrate the final rate and cadence. Separate the plan probe,
instrumentation cost and warmup from timed intervals.

## Measurement boundaries

The [pgbench log](https://www.postgresql.org/docs/19/pgbench.html)
includes schedule lag in rate-limited latency. Use the logged completion
timestamp minus latency to reconstruct scheduled arrivals. Do not add lag
twice. Track late completions and transaction counts separately.
[Relation statistics](https://www.postgresql.org/docs/19/monitoring-stats.html)
and [cgroup v2 counters](https://docs.kernel.org/admin-guide/cgroup-v2.html)
observe different layers. The VM's block device may itself be cached.
The [19.0 bulk-read implementation](https://github.com/postgres/postgres/blob/REL_19_0/src/backend/storage/buffer/freelist.c#L412-L451)
uses the I/O concurrency and combined read limit when sizing its ring.
Capture [effective settings](https://www.postgresql.org/docs/19/runtime-config-resource.html)
and bulk access counts before attributing behavior to the ring.
