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
