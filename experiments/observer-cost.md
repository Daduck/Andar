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

## Initial cost result

**Six of eight passed. Keep forwarding closed.** At `919c6a9`
the synchronous 8 KiB stream control varied by 16.079%. The cold
control passed, but the observer increased median time by 5.29%,
above the 5% limit. These failures have distinct interpretations.
The stream result is inconclusive. The cold series missed the cost
target with stable controls. All changes and quartiles below are
percentages. Positive favors the instrumented build.

| Method | KiB | Profile | A/A | Five changes (%) | Q1 | Median | Q3 | Decision |
|---|---:|---|---:|---|---:|---:|---:|---|
| sync | 8 | stream | 16.079% | −2.96, −5.66, −4.15, −6.26, −6.00 | −6.00 | −5.66 | −4.15 | inconclusive |
| sync | 8 | cold | 1.695% | −5.89, −3.16, −6.08, −4.57, −5.29 | −5.89 | −5.29 | −4.57 | diagnostic only |
| sync | 128 | stream | 0.136% | −2.19, −2.13, +4.22, −2.94, −2.57 | −2.57 | −2.19 | −2.13 | within budget |
| sync | 128 | cold | 0.005% | −1.45, −1.29, −0.63, −4.15, −1.33 | −1.45 | −1.33 | −1.29 | within budget |
| worker | 8 | stream | 1.972% | +14.50, +2.41, −0.89, −1.64, +0.77 | −0.89 | +0.77 | +2.41 | within budget |
| worker | 8 | cold | 3.159% | +0.72, +3.74, +1.46, +0.57, +1.71 | +0.72 | +1.46 | +1.71 | within budget |
| worker | 128 | stream | 1.628% | −2.19, −2.25, −1.65, −3.77, −0.60 | −2.25 | −2.19 | −1.65 | within budget |
| worker | 128 | cold | 2.186% | −2.14, −2.89, −2.54, −2.25, −2.02 | −2.54 | −2.25 | −2.14 | within budget |

All 3,072 measured queries matched the required per-scan work. The
four cells replayed 5,658,360 pages including planning, warmup and
answer checks. There were three new workers, no recorded throttles,
288 clear host receipts, 1,588 samples and a maximum gap of 286 ms.
Two guest replays matched capture. ARM64 and Windows independently
replayed the archive and matched the recount. LF-terminated SHA-256:

* Report `b871da92fc7049219d587c6def1d3cfc79ac4af27f05016c1e5058490c992be0`
* Recount `92c94f068b244701320f926b456bbf2c293fe98d300af68c3b317a297f6e0932`

A2 was slower in 31 of 40 comparisons. All 31 used more combined
scheduled CPU. Thirty were also slower on scans 9–32. In the
failed stock control the second member took 256.882 ms longer.
Only 67.470 ms of the difference came from scans 1–8.
For synchronous cold 8 KiB the median extra backend CPU was
85.86 ms over 32 scans. In worker cold 8 KiB, median backend CPU
fell by 44.71 ms but median worker CPU rose by 128.17 ms.
A shorter SQL duration need not save CPU. Do not treat a positive
entry in this table as a storage speedup.

## Fixed settings inputs

The `--fixed` build at `a4e8e35` retained the same stock executable
and marker. The observed executable SHA-256 was
`edc7e3a721498f6dd5be6f2a8b0d8a0bbe148bfdd7ae8e527a07f2a7de5a576d`.
The archived packet was
`7cdd787676ddffdc6ff618e8c665a87b10352794b06e88a403f149165a4af436`.
The untimed journal at `e50e6ec` matched the first A2 study on
counts, faults, exposure and width histograms in all four cells.
Two local replays matched capture. ARM64 reproduced the report and
independently counted 710,294 operations over the 256 main scans.
The report SHA-256 including LF was
`507f12e046a12f41b90eae5ca1933400b509b7869fdafd62bac2cf60a67a001b`.

Follow the [same capture and replay steps](#capture-and-replay) in
a new root. Use `--fixed` on the build script and every
`lab.range_cost` invocation. Use the fixed report for `mapped.json`
and include the [initial report and recount](#initial-cost-result)
as `initial.json` and `initial-check.json`. Both variants use the
same A2 decoder. Leave `lab.exposure mapped` and the independent
recount commands unchanged.

## Interrupted fixed settings attempt

A competing job started on the physical host during the untimed
prerequisite at `cdf996a`. The first open request was refused as busy.
There were zero completed members, one host sample and no timing
decision. The guest exited with code 1. The archived bundle SHA-256
was `804ffc86380a50c4e4061d634af312fb372e40a39448ba7deae6da228a6fcbe2`.
Keep it separate from the one full replacement using the unchanged
packet, source and supervisor after fresh admission.

Inspect either complete or stopped host logs with
`python3 -m lab.activity --cost --diagnose runs/host.log`. A full
transcript alone still awaits verification against the cell archives.
For a pipe test, set both `-Probe` and `-Cost` on the supervisor
and use `python3 -m lab.activity --probe --cost` as its child.
A probe has a reserved nonce and cannot qualify a measurement.

## Fixed settings result

**Eight of eight passed** on the full replacement at `cdf996a`.
The largest absolute control drift was 2.382%, the worst median
change was −2.82% and the lowest first quartile was −3.66%.
These qualify observation only for this split matrix. The two
implementations ran in separate series. The result cannot isolate a
per-lookup cost or prove that caching settings alone caused the change.

| Method | KiB | Profile | A/A | Five changes (%) | Q1 | Median | Q3 | Decision |
|---|---:|---|---:|---|---:|---:|---:|---|
| sync | 8 | stream | 0.240% | −0.57, −3.66, −1.58, −2.82, −9.46 | −3.66 | −2.82 | −1.58 | within budget |
| sync | 8 | cold | 0.515% | −1.69, −2.01, −2.93, −1.82, −3.79 | −2.93 | −2.01 | −1.82 | within budget |
| sync | 128 | stream | 2.098% | −3.59, −0.44, −0.67, −2.03, −1.03 | −2.03 | −1.03 | −0.67 | within budget |
| sync | 128 | cold | 0.603% | −2.78, −2.24, −0.81, −0.57, −3.17 | −2.78 | −2.24 | −0.81 | within budget |
| worker | 8 | stream | 2.382% | +0.85, +1.12, −1.05, −1.72, −8.99 | −1.72 | −1.05 | +0.85 | within budget |
| worker | 8 | cold | 0.910% | +0.58, +2.84, −3.48, +6.07, +1.30 | +0.58 | +1.30 | +2.84 | within budget |
| worker | 128 | stream | 1.027% | −0.91, −0.56, −0.47, −1.25, −1.87 | −1.25 | −0.91 | −0.56 | within budget |
| worker | 128 | cold | 0.944% | −0.08, +5.59, +5.12, −0.56, −0.89 | −0.56 | −0.08 | +5.12 | within budget |

The 96 members yielded 3,072 matching measured queries. Of these
1,280 ran with tracing. All 5,658,360 pages in the traces including
preparation, warmup and final answers were replayed against the
frozen exports. The scheduler checks saw two new workers and no
throttling. The 288 clear receipts covered 1,584 host samples with
a maximum gap of 290 ms. A competing job was observed during
subsequent offline replay, outside the measured windows. Both
guest replays and the independent recount matched the controller
and ARM64 replays. SHA-256 including LF:

* Report `3e4613ae3b1ace8017318410f8cf7b2786687c2ac9bd07ec341343f09010a3bd`
* Recount `5e7c255db26007585234cda0a3d22df7862176e0c9e3abd6a8a14624cf060a77`

The observer was slower in 32 of 40 pairs. In 31 of those 32 it
used more combined CPU. In 28 it was also slower over scans 9–32.
The cold worker 8 KiB cell had a positive time change even though
median worker CPU rose by 79.38 ms per member. Account for all
processes in subsequent work. Keep the original result, interrupted
attempt and this outcome separate.
