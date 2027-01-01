# 7c.1 · Forwarding in four independent units

## Registration

Both [continuous trials](observer-forward.md#decision-after-the-replacement)
stopped on host admission. Test whether the same pass-through meets
the [original cost limits](observer-cost.md#before-timing) when a host
can be released between configurations. The shorter requirement for
uninterrupted host availability changes the study design. Keep all
previous attempts separate. Use only new measurements. The registration
identifier is `forward-units-v1`.

Use the same dedicated physical host and guest, fixed PostgreSQL
packet, frozen reader, coalesced relay, Docker image, shared buffers,
CPU placement, concurrency, 512 MiB and two CPUs per container.
Pin one clean revision before the first attempt. Verify the pinned
host key and physical placement externally. Keep the same guest
identity across fresh boots. Never pool timings across hosts.

Use this fixed order, one boot per attempt.

| Unit | Method | Limit | Members | Host receipts |
|---|---|---:|---:|---:|
| sync-8 | sync | 8 KiB | 24 | 72 |
| sync-128 | sync | 128 KiB | 24 | 72 |
| worker-8 | worker | 8 KiB | 24 | 72 |
| worker-128 | worker | 128 KiB | 24 | 72 |

For each unit, rerun the full untimed four-cell reference, independent
width check and all four peer fault controls before measuring. Retain
the original 900-second and 128 MiB limits per cell, the same activity
supervisor and the checks before start, before SQL and after SQL. Never
reserve a machine or change competing jobs. A deferred admission before
launch consumes no attempt.

Each unit has stream then cold, each with a stock pair and five
alternating stock/forwarded pairs of 32 measured queries per member.
Require every scan, SQL answer, trace, width, relay acknowledgement
and host receipt. No partial units, individual retries or selection
on observed costs. Retain the first complete result for every unit,
including noisy and negative results. Allow **one replacement per
unit** only after a recorded external refusal with no pending report.
Keep the entire refused attempt, verify it before proceeding and start
that unit again from a new boot. A missing journal, verification
failure or second refusal ends qualification. At most eight launches.

## Decision

Require two byte-identical complete offline replays of each unit,
matching its capture, an independent recount, and controller and
ARM64 verification. Require distinct boots, fresh generations, the
same build and complete independent host transcripts. A single unit
has no overall verdict. Across the four completed units require
96 members, 3,072 measured queries, 1,280 instrumented queries,
288 clear receipts and all eight comparisons. For every comparison
require equal work, stock drift at most 5%, median change at least
−5% and lower quartile at least −10% using the registered signed
change. Do not average away any failures. Report costs for every
cell, including relay and peer CPU. A passing result requires a
separate decision before live byte comparisons.

## Capture and replay

Use the [supervised transport](observer-activity.md#capture-and-replay)
with the [fixed inputs](observer-cost.md#fixed-settings-inputs) and
[relay inputs](observer-forward.md#batching-before-timing). Pin the
same verified source snapshot on all hosts. Use a fresh guest work
directory and a new private host log on every attempt. Keep the
activity supervisor and the registered household idle threshold.
Include `-Cost -Unit sync-8` on the Windows watcher and the same unit
on the guest. Before timing, exercise the pipe without PostgreSQL with
`-Probe` on the watcher and `python3 -m lab.activity --probe --cost --unit sync-8`
on its child. Check all 72 responses. Never reuse that probe log.

Example for the first configuration, inside the supervised guest.
The relay is the frozen Linux executable. Only the capture command
uses the activity pipe. After capture, transfer the exact independent
host transcript to `runs/host.log` and disconnect the activity pipe
before offline replay.

```sh
python3 -m lab.range_cost runs/trial runs/prior --fixed --forward --unit sync-8 --attempt 1 --run ../mapped.tar --relay ../relay
```

```sh
python3 -m lab.range_cost runs/trial runs/prior --fixed --forward --unit sync-8 --attempt 1 --host-log runs/host.log > runs/review-a.json
python3 -m lab.range_cost runs/trial runs/prior --fixed --forward --unit sync-8 --attempt 1 --host-log runs/host.log > runs/review-b.json
cmp runs/review-a.json runs/review-b.json
python3 -m lab.exposure mapped runs/trial/reference runs/prior > runs/ref.json
python3 -m bench.observer.check_cost runs/trial runs/review-a.json runs/ref.json runs/host.log > runs/check.json
```

Change the unit consistently for subsequent configurations. Use
`--attempt 2` only for an externally refused first attempt. Verify
the revision, host identity, shutdown and transferred checksums for
each job. On the controller keep exactly one folder per unit under
`runs/matrix`. Within each use `1` and, only for a replacement, `2`.
Store the external `host.log` and the complete guest `runs` directory
inside each numbered folder. Keep the original transport artifacts
outside this layout. A refusal requires its original request, build
and ordered host log with a terminal refusal. Use
`python -m lab.activity --diagnose --cost --unit sync-8 PATH_TO_HOST_LOG`
for inspection. An interrupted attempt cannot qualify a unit.

On the controller and ARM64 verifier build the pinned locked release
`frozen` example. Run `python -m lab.forward_units runs/matrix`
offline on both copies. Compare the complete canonical report after
normalizing only the terminal newline. The command recomputes every
completed unit and the independent recount before combining results.
Confirm the two machines agree before interpreting the aggregate
or authorizing a next step. Private journals include hashed guest
and boot identifiers. Never publish them.

## Local rehearsal

This separate exercise uses real isolated SQL and simulated host
replies. Its purpose is to test capture, refusal, restart and aggregate
verification. Use a single local Docker engine with spare capacity,
one clean pinned checkout, the same locked release `frozen` example
and the private input bundle from the physical procedure. The bundle
contains the files pinned in `lab.range_cost.FORWARD_INPUTS`, stock
`request.json` and `build.json`, `mapped.tar` and `relay`. Never use
a production database, network service or physical matrix directory.

```sh
cargo build --locked --release --example frozen
python -m lab.rehearsal runs/rehearsal --unit sync-8 --inputs runs/inputs
python -m lab.rehearsal runs/rehearsal --unit sync-128 --inputs runs/inputs
python -m lab.rehearsal runs/rehearsal --unit worker-8 --inputs runs/inputs
python -m lab.rehearsal runs/rehearsal --unit worker-128 --inputs runs/inputs
python -m lab.rehearsal runs/rehearsal
```

Use a new directory for the matrix. Each capture requires a fresh unit
directory. The first sync-8 attempt receives a simulated busy response
at its first admission. Keep it alongside the replacement. Every
completed unit must produce two matching offline replays and pass
an independent recount. The last command checks the four units again.
The [loopback panel](../docs/progress-website.md#local-forwarding-journals)
can follow host logs independently of those checks.

The reserved zero nonce, `local-rehearsal` identity and absence of guest
and boot identifiers keep these records out of the physical matrix.
The combined rehearsal report has no pass/fail decision about cost.
As a negative control, `python -m lab.forward_units runs/rehearsal`
must reject these journals. Keep the physical procedure unchanged.

## Rehearsal result

At `8fc4f6d` on the Windows controller the simulated interruption
stopped sync-8 at its first admission. Its replacement and the other
three units completed. All five attempts used the same build and distinct
references. Each complete unit matched both replays and the independent
recount. A further combined replay verified all four units together.

| Unit | Attempts | Completed members | Scans | Synthetic receipts |
|---|---:|---:|---:|---:|
| sync-8 | 2 | 24 | 768 | 72 |
| sync-128 | 1 | 24 | 768 | 72 |
| worker-8 | 1 | 24 | 768 | 72 |
| worker-128 | 1 | 24 | 768 | 72 |

The 3,072 scans include 1,280 forwarded scans with live acknowledgements,
160 per profile and unit. The relay handled 7,547,500 records in 70,014
batches, 483,040,000 bytes in each direction. All eight groups ended
with zero pending records. The simulated refusal stays outside the 288
completed receipts. The physical evaluator rejected the rehearsal for
missing guest or boot identity. Neither this run nor the prior 960
forwarded scans count toward the physical matrix below.

## Physical result

At `875547e` the same qualified x86-64 host ran the four units on
four distinct boots of its dedicated Ubuntu guest. Each completed
on its first attempt. Two admission checks timed out before the
first launch. Competing work delayed the second launch. No refusal
occurred inside a unit. The supervisor verified shutdown after each
unit. The separate 72-response probe on every boot contributes no
receipts below.

All 96 members, 3,072 queries and 288 activity receipts passed the
integrity checks. Both guest replays matched capture. The independent
recounts and the two complete offline evaluations on Windows x86-64
and macOS ARM64 agreed. The LF-terminated report SHA-256 was
`e4af7e7344d3658870373112748721b3aa1e5df800f3d84e9796038dcd6c9ede`.

| Unit | Members | Host samples | Largest gap ms | Peak host CPU % |
|---|---:|---:|---:|---:|
| sync-8 | 24 | 321 | 193 | 20 |
| sync-128 | 24 | 288 | 208 | 16 |
| worker-8 | 24 | 425 | 208 | 25 |
| worker-128 | 24 | 630 | 265 | 38 |

### SQL comparison

Seven of eight comparisons met the budget.
Every pair matched page work. All values below are percentages. Drift
is the absolute difference between two stock controls relative to the
first. Positive change means less time for the forwarded member.
Changes are in capture order. The middle three sorted changes give
the inclusive quartiles. No averaging or rounding enters the decision.

| Unit | Profile | Drift | Five changes | Q1 / median / Q3 | Verdict |
|---|---|---:|---|---|---|
| sync-8 | stream | 0.09 | -1.71, -0.24, -1.63, -2.14, -4.22 | -2.14 / -1.71 / -1.63 | within budget |
| sync-8 | cold | 14.13 | -0.66, -1.34, -2.44, -1.82, -2.53 | -2.44 / -1.82 / -1.34 | inconclusive |
| sync-128 | stream | 0.50 | -0.76, +1.47, -4.32, -0.11, -0.72 | -0.76 / -0.72 / -0.11 | within budget |
| sync-128 | cold | 0.97 | -1.41, -1.40, +0.90, -0.01, -2.95 | -1.41 / -1.40 / -0.01 | within budget |
| worker-8 | stream | 2.59 | -1.84, +4.71, -1.03, +7.82, +1.14 | -1.03 / +1.14 / +4.71 | within budget |
| worker-8 | cold | 0.68 | +2.21, +4.59, +2.47, +3.63, +2.91 | +2.47 / +2.91 / +3.63 | within budget |
| worker-128 | stream | 3.09 | -1.62, -0.79, -2.41, -0.93, -1.84 | -1.84 / -1.62 / -0.93 | within budget |
| worker-128 | cold | 0.29 | -2.84, -0.20, -2.53, -1.70, -1.95 | -2.53 / -1.95 / -1.70 | within budget |

### CPU and scan groups

Values in ms. The first six columns after the profile are median
within-pair differences, forwarded minus stock. Positive means more
time. Split SQL time at query eight. Sum scheduled CPU and run-queue
delay over all groups, including newly observed I/O workers. Each
median is independent. The last two columns are median process CPU
for the whole forwarded member including setup and drain. They are
not part of the SQL clock.

| Unit | Profile | SQL | 1-8 | 9-32 | Backend | Workers | Queue | Relay | Peer |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| sync-8 | stream | 27.13 | 9.68 | 23.94 | 25.28 | 0.00 | 1.47 | 71.80 | 36.85 |
| sync-8 | cold | 30.09 | 7.41 | 16.10 | 28.91 | 0.00 | 0.29 | 63.18 | 26.19 |
| sync-128 | stream | 10.14 | -0.81 | 2.34 | 5.41 | 0.00 | 0.83 | 51.90 | 22.09 |
| sync-128 | cold | 20.14 | 3.55 | 8.19 | 18.14 | 0.00 | 0.83 | 59.42 | 30.26 |
| worker-8 | stream | -26.63 | -19.54 | 1.33 | -64.41 | 44.37 | 121.70 | 78.61 | 35.44 |
| worker-8 | cold | -73.04 | -33.89 | -28.00 | -107.98 | 14.03 | 167.14 | 84.45 | 33.26 |
| worker-128 | stream | 57.27 | 15.82 | 44.64 | 16.54 | 21.74 | 10.30 | 119.69 | 57.76 |
| worker-128 | cold | 74.62 | 14.76 | 59.86 | 9.64 | 24.05 | 8.23 | 118.30 | 56.38 |

### Relay accounting

The peer acknowledged events during all 1,280 instrumented queries,
160 per row. All rows drained to zero pending. The relay handled
7,547,500 records in 78,658 batches, 483,040,000 bytes in
each direction. Report peak queued records, maximum residence, total
copy and echo time over five members and longest single echo. These
intervals may overlap query execution.

| Unit | Profile | Records | Batches | Peak | Max residence ms | Copy ms | Echo ms | Longest ms |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| sync-8 | stream | 1,325,165 | 6,723 | 469 | 3.39 | 3.28 | 478.32 | 1.65 |
| sync-8 | cold | 1,504,365 | 7,771 | 516 | 4.02 | 3.53 | 358.86 | 2.93 |
| sync-128 | stream | 442,295 | 5,737 | 213 | 3.24 | 1.46 | 316.99 | 2.17 |
| sync-128 | cold | 501,925 | 6,522 | 176 | 3.36 | 1.63 | 459.33 | 2.28 |
| worker-8 | stream | 1,325,165 | 9,456 | 442 | 4.10 | 3.91 | 701.74 | 3.01 |
| worker-8 | cold | 1,504,365 | 10,920 | 452 | 4.08 | 4.63 | 724.58 | 2.94 |
| worker-128 | stream | 442,295 | 14,921 | 49 | 3.13 | 2.40 | 821.65 | 2.01 |
| worker-128 | cold | 501,925 | 16,608 | 52 | 4.38 | 2.63 | 842.55 | 2.98 |

### Decision

**Inconclusive.** Seven comparisons met the budget. The remaining
comparison failed the stock control. Neither a positive estimate nor
a clean receipt changes that gate. Do not retry the noisy unit. The
positive worker-8 medians do not establish a storage improvement.
The relay and peer still used CPU. The slower worker-128 medians
also include extra backend and worker CPU.

Post hoc diagnostic for the two cold sync-8 stock members, in ms.
The first took 1,896.210 and the second 1,628.327. Of the 267.883
difference, 67.887 occurred in scans 1–8 and 199.996 in scans 9–32.
Backend scheduled CPU fell by 267.891 ms. Backend queue delay fell
by only 0.959 ms. Neither member reported throttling. Page work
matched. This does not identify a cause. Dropping the first group
would leave most of the difference and would change the protocol.

Before another forwarding study, register a stock-only cold sync-8
control across fresh boots. Separate the first restart from later
restarts. Retain all groups, executor CPU, queue delay, physical
placement and host activity. Evaluate any stabilization change on
independent boots. Require the original stability limit. A new
forwarding decision would still need a new complete matrix and
separate review under [0016](../docs/decisions/0016-range-observer.md).
