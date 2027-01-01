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
forwarded scans count toward the new physical matrix. Its eight cost
comparisons and independent ARM64 verification remain open.
