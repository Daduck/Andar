# 7b.2 · Mapped observer cost

## Before timing

The [split stock matrix](observer-placement.md) and untimed A2
correctness exercise are separate prerequisites. Require full offline
reproduction, independent counts and ARM64 verification before starting
the study. Bind the input reports and packet by hash. Use the same
dedicated guest, four vCPUs, 8 GiB, native x86-64 container and pinned
PostgreSQL 19.0 build. Require the exact stock executable in both
packets. No other workload on the physical host. Require a fresh A2
correctness and histogram pass on that boot. Every measured profile
must match the prechecked per-scan exposure.

Hypothesis: removing individual append syscalls brings the A2 observer
within the [original budget](observer-exposure.md#correctness-and-cost).
Keep the million-row fixture and 16 MiB of shared buffers. Test sync
8 and 128 KiB, then worker 8 and 128 KiB. One fresh isolated cluster
per cell, two CPUs, 512 MiB, 900 seconds, 128 MiB retained per cell.
Use split CPU masks, default worker scaling and I/O concurrency 16.
Each server restart runs a prepared aggregate, one excluded warmup,
32 measured scans and a final answer. Preserve the same eight-scan
censuses and full host checks. Require 288 clear receipts. No new
physical reservations, changes to other workloads or VM services.

For stream then cold, run one stock/stock pair and five stock/A2
pairs, alternating stock first on odd comparisons. Record every
execution plan with BUFFERS, TIMING OFF and SUMMARY ON. Sum the
32 executor times in microseconds. Exclude setup, markers, eviction,
snapshots and compression. Compress closed trace files losslessly
after server shutdown. Keep the 32 MiB raw limit per stream and
require exact ticket coverage, correct phase boundaries and complete
page coverage. Preserve page identities and replay each against its
frozen export.

Require absolute A/A drift at most 5% of the first member and
identical work, valid traces and answers. Calculate each change as
100 × (stock − A2) / stock. In all eight comparisons require median
at least −5% and inclusive lower quartile at least −10%. Retain
inconclusive and negative outcomes. One series, one independent
replacement only after external interruption, no individual retries.
Run two complete offline evaluations, a separate recount and an ARM64
replay. A pass still requires the adapter decision in
[0016](../docs/decisions/0016-range-observer.md).

## Capture and replay

Use the [supervised transport](observer-activity.md#capture-and-replay)
with `-Cost` on `bench/observer/watch.ps1`. Its standard streams
carry admission messages only. The supervisor must cover the whole
capture, including the fresh untimed precheck. Copy the completed
transcript into the guest as `runs/host.log` after capture exits.

The pinned study requires the private A1 `request.json` and
`build.json`, the [qualified stock report and detailed recount](observer-placement.md#split-stock-result)
as `stock.json` and `stock-check.json`, and the [mapped correctness
report](observer-placement.md#mapped-correctness-result) as
`mapped.json` under `runs/prior`. The report digests include the final
LF. Check the exact archived A2 packet as well. Tar timestamps and
generation IDs can differ on a new build. New inputs require their
own registration and full qualification. Never substitute reports
after reviewing a timed outcome.

Build the locked release `frozen` example. Run only the first command
through the supervisor, from a clean measurement tree in the approved
isolated guest. The remaining commands read the journal offline.

```sh
python3 -m lab.range_cost runs/trial runs/prior --run runs/mapped.tar
python3 -m lab.exposure mapped runs/trial/reference runs/prior > runs/ref.json
python3 -m lab.range_cost runs/trial runs/prior --host-log runs/host.log > runs/review-a.json
python3 -m lab.range_cost runs/trial runs/prior --host-log runs/host.log > runs/review-b.json
cmp runs/review-a.json runs/review-b.json
python3 -m bench.observer.check_cost runs/trial runs/review-a.json runs/ref.json runs/host.log > runs/check.json
```

Compare the captured `runs/trial/pending.json` with the replay excluding
the final newline. The independent Python reader checks times, tickets,
histograms, scheduler groups, masks, admissions and the decision.
The primary replay also checks block identities against the export.
Keep per-cell results and the exact code revision alongside the
private journal.

## Descriptive checks

Before opening the timed results, retain the signed difference
for scans 1–8 and 9–32 in each pair. Sum scheduled CPU separately
for backend and workers, including new workers from their first
appearance. Count backend voluntary switches. Compare with the
same stock member within each pair. Test whether a slower observer
also used more CPU and whether the effect persists after the first
eight scans. These diagnostics cannot change a verdict, identify
device latency or assign causality to one call.

Run `python3 -m bench.observer.cost_groups runs/review-a.json` only
after the report passes replay and recount. Differences are A2 minus
stock, or second minus first for controls. A positive duration here
means more time. The primary cost percentage above has the opposite
sign. The group report includes excluded and inconclusive cells.

## Fixed settings variant before capture

The first A2 guest report failed both sync 8 KiB decisions. Keep that
series intact. A source review found that every targeted asynchronous
operation calls `andar_match` at staging, result interception and
completion. The helper looks up three environment entries and parses
identifiers each time. The fault path also checks the environment for
every normal result. These values are fixed for the lifetime of a
disposable server, including its forked I/O workers.

Test one additional implementation. Resolve the three fixture IDs
once per process or inherited copy and remember whether fault injection
is enabled. Never cache environment pointers. Keep the same A2 format,
ticket allocation, startup environment and separate server per fault.
Do not reuse the optimization for mutable server configuration.
Hypothesis: fewer lookups reduce CPU consumption in the sync 8 KiB
cells enough to meet the original limits. A different process layout,
page faults, scheduling or shared counter contention could dominate.

Build from the same pinned source and require byte-identical stock
and marker executables and a different observed executable. Repeat
the full untimed checks, both offline replays and independent ARM64
recount on the new packet. Require the previous A2 report to have
completed verification before timing. Use the same qualified stock
matrix, one fresh guest precheck, the full eight comparisons, resource
caps and rules above. Keep the internal stock pairs and alternating
order. Register packet and report digests first. One complete series
for this variant only, with one replacement solely for external
interruption. No pooling with the first study, no change to the
thresholds and no inference of a per-lookup cost from separate runs.
