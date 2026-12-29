# 5a | Stock PostgreSQL 19 under a fixed memory cap

The [results](pressure-results.md) and [later diagnostic schedule](pressure-supplement.md)
are separate from the following frozen primary rules.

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

## Frozen comparison

The sizing pilot used seeds 5301 and 5302 on Linux amd64 under WSL2.
Repeated scans at 8, 192 and 1,280 MiB reached the three target states
at 1 GiB. Four timed scans on the large fixture charged about 3.7 GiB of
VM reads in one pilot. The largest pilot scan median across variations
was about 2.02 s. These observations determine sizes and a three-second
cadence only. Exclude all pilot seeds. Keep actual relation and index
sizes and instrumented plans in each receipt.

Use the [fixed schedule](../lab/pressure.py) with the official multi-arch
PostgreSQL 19.0 index pinned by the original smoke test. Require native
Linux, cgroup v2, four CPU equivalents, no container swap, 128 MiB shared
buffers, 16 effective I/O concurrency and serial plans. The image provides
pgbench, psql, Bash, awk and timeout. No additional runtime packages.
Each member creates a new database with 100,000 indexed hot keys and
an unlogged history heap of seven rows per 8 KiB page. Freeze, analyze
and checkpoint before observing the plans. No concurrent writers.
Verify point value, hot checksum, report row count and two sums.
Each control includes a warm scan and a second independently counted
probe before the two-second hot warmup. No cache flushes.

On that second probe classify at least 95% shared hits as resident.
Otherwise require at least 20% of pages read by PostgreSQL. At most
5% of the heap size in cgroup reads with zero file refaults qualifies
as cached. At least 25% with refaults or positive stall time qualifies
as pressure. Leave gaps unknown. Reject a mismatched start. Record
actual timed traffic separately, including hot reads, temp activity,
throttling and parallel workers. Exclude OOM, swap and errors. Measure
block traffic at the Linux cgroup boundary. No host SSD inference.

### Sequence and cost

Each fresh cluster runs one member. The local rate is 2,000 scheduled
lookups/s at one or eight clients. Require preflight throughput at least
90% and p99 schedule lag below 10 ms in each cell. Require at least 95%
of nominal arrivals across 27 seconds. Log every transaction, without
latency skips or retries. Report arrivals, completions, delays at least
1 ms, and nearest-rank p50, p95, p99 and diagnostic p99.9. Count by
scheduled arrival for latency and separately by finish for throughput.
The offer is a seeded random process. Do not equate a difference from
the nominal count with missing transactions. Cross-check all processed
transactions and reject failures and sequence gaps.

Exclude second zero from the baseline. Use seconds [1,5), [5,17) and
[17,27) for before, exposure and after. Schedule four reports at 5, 8,
11 and 14 seconds. Require launches within 250 ms, each under three
seconds with real overlapping completions in mixed runs. Durations
include report-client startup. Compare whole exposure intervals, not
selected slow requests. The continuous diagnostic runs until the first
scan ending at or after 17 s. Measure recovery from the actual final
completion. The fixed after interval can differ from recovery.

Use each pair's seed for both members, alternating which runs first.
All six cells run one preflight pair (54000 series), five lookup-only
A/A pairs (55000) then five lookup-only versus fixed pairs (56000).
Reserve five more large, eight-client pairs (57000) for confirmation
regardless of outcome. Use five fixed mixed A/A pairs (58000) before
testing each single change against fixed mixed stock, five pairs each
(59000 series). Test a 2 GiB cap, 256 MiB shared buffers, effective I/O
concurrency 1 and disabling periodic sampling. Expect 2 GiB to reach
the cached state. Keep the 1 GiB limits for other changes. Finally
compare lookup-only with continuous scans (60000, five pairs) and run
the three scan-only diagnostics (61000). No retrospective tuning.

The 205 members take about two hours at pilot costs of 31–40 s each.
Reserve 180 s per admission including a 150 s command timeout. Charge
a missing receipt in full. Retain every exclusion and investigate
before retrying an interrupted member. Never replace a valid result.
Keep at least 16 GiB free before launch. Reserve 4 GiB for journals,
8 GiB for one disposable cluster, temporary logs and runtime, 4 GiB
for pilot, checkouts, transfers and review. Use one root per host and
a 22-hour execution ceiling after reserving two hours for pilots.
Stop on host pressure. Do not restart a failed study with fresh limits.

### Decisions

Use [paired improvements](README.md#comparison-protocol). Positive
favors the second member. Within each machine and cell take the largest
absolute A/A change as noise per metric. A mixed-versus-mixed comparison
uses its own mixed noise. Report five individual effects, median and
inclusive IQR. An IQR entirely inside the noise band is unchanged within
resolution. An IQR entirely above or below it is resolved in that
direction. A partial overlap or a noise band wider than the practical
threshold is inconclusive. Require a resolved median loss of at least
10% for lookup p99 or 5% for completion rate, judged separately.
Also report scan cost with a 10% guardrail for a useful setting change.
Never award a win for fewer completed reports. Require matching findings
on two independent machines for a replicated claim.

For recovery use three consecutive one-second bins back within the
pre-scan p99 and throughput guardrails. Expand the 10% upper latency
and 5% lower rate margins by the larger local A/A noise if necessary.
Report the first qualifying bin's start, and censor if none qualify.
Compare to the corresponding lookup-only recovery, treating at least
two additional seconds beyond the largest absolute paired A/A recovery
difference as practically relevant. A censored observation prevents a
definitive recovery verdict. Report additional lookup latency in
request-seconds using the difference in mean latency times the paired
reference arrival count. This includes service and queue time.
