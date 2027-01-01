# 7c.2 · Stock restart stability

## Registration

[The 7c.1 control](forward-units.md#physical-result) lost 267.883 ms across
two unchanged cold sync-8 members. Scheduled backend CPU differed by
267.891 ms. The queue difference was under one ms. This suggests testing
a restart transient. It does not identify a cause. Do not remove early
scans. Preserve the previous verdict and all four original units.

Use the same dedicated host, fresh four-vCPU guest boots, stock PostgreSQL
19 binary from the fixed packet, one million rows, split placement, 16 MiB
shared buffers, concurrency 16, sync and 8 KiB. Check the pinned image,
build, SQL oracle and per-scan page profile. Only stock executes measured
queries. No forwarding. The untimed mapped width prerequisite stays
separate. One cell per boot, stream then cold. Restart for each member.
Retain one excluded warmup and all 32 timed queries, grouped by eight.
Run six consecutive stock pairs per profile, 24 members and 72 receipts
per boot. Keep both host transcripts and verify them independently.
The activity probe on each boot contributes no measurements.

A uses the existing restart schedule. B waits two seconds between host
admission and each server start. This is the only intervention. Count
the delay separately from query time. Hypothesis: the pause reduces
carryover from the previous shutdown. It may also reduce CPU frequency.
Do not change any power settings. Capture host-reported frequencies at
receipt boundaries if supported. Treat them as samples, never effective
guest clock rates. Retain the split masks, host CPU, sample gaps, backend
and worker CPU, births, queue delay, throttling, read calls and group
times. Report the first restart of each profile separately from later
restarts. Sync should have no I/O workers. No inference about unobserved
hypervisor scheduling or device traffic.

Use four calibration boots in order A B B A. Compare absolute percentage
drift against the first member in each pair. The primary control is
cold pair zero, matching the prior failure. Also require stable later
cold restarts. Choose B only if it reduces the worst first-pair drift
and has no more cold pairs above 5% than A. Otherwise retain A. Freeze
the choice and actual four calibration report hashes before validation.
Use two further fresh boots with that one setting. Require **every**
cold pair on both validation boots to meet 5%, plus the first stream
pair on each boot, equal work, correct answers, masks and complete
receipts. Retain and report all other stream pairs as diagnostics.
The decision concerns cold sync-8 stability only. Never pool raw times
across boots. No timing-based replacement or tuning on validation.

Apply the prior worker gates before start and at open, begin and end
of every member. Use a separate input and transcript per attempt,
900 s, 512 MiB and two CPUs per container, 128 MiB per output.
No concurrent heavy job on this host. One replacement per scheduled
boot only for a documented external refusal without a completed report.
Preserve partial data. Stop on missing evidence, discrepancy, resource
violation or repeated refusal. Pre-launch deferrals consume no attempt.
Require two matching guest replays, independent SQL and scheduler
recounts, controller and ARM64 agreement. An unstable result stops
qualification. A stable result allows registration of a **new complete**
7c.3 matrix under [0016](../docs/decisions/0016-range-observer.md).
No old measurement can count toward it or authorize live page hooks.

## Capture and replay

Use the [four-unit transport](forward-units.md#capture-and-replay)
with the fixed packet, inputs and frozen reader. Use sync-8 and
`-Cost -Frequency` on the existing watcher, including its initial
probe. The sidecar appends `.mhz` to the external host log. An
unsupported frequency query produces an explicit unknown. Preserve
the original journal and channel. Use a fresh private directory
per attempt. The guest capture needs the real activity channel.

```sh
python -m lab.restarts runs/trial runs/prior 1 --run ../mapped.tar
python -m lab.restarts runs/trial runs/prior 1 --host-log runs/host.log > runs/review-a.json
python -m lab.restarts runs/trial runs/prior 1 --host-log runs/host.log > runs/review-b.json
cmp runs/review-a.json runs/review-b.json
```

Advance the number in schedule order. Retain the guest runs directory
and external host.log, host.log.mhz and probe.log in a numbered attempt
directory under each numbered boot, starting at 1. Build the locked
release frozen example for offline replay on both machines. Compare
the complete canonical reports, allowing terminal newline differences.

```sh
python -m lab.restart_matrix runs/matrix > runs/calibration.json
```

Only after both reports agree, save the exact choice object as a
separate immutable choice.json. Include `--lock runs/choice.json` on
both capture and replay of boots 5 and 6. Recompute the complete
history on both machines with that same file.

```sh
python -m lab.restart_matrix runs/matrix --lock runs/choice.json
```

The calibration has no stability verdict. The six-boot report must
reproduce the frozen choice from the original four captures.

## Stopped calibration

After a second documented external refusal in a calibration slot,
retain both attempt directories, both original host logs with frequency
sidecars and all earlier slots. The request's unit is the sole sync-8
cell in that boot. Its embedded attempt stays 1. The enclosing scheduled
slot and attempt directories distinguish replacements. Require distinct
boot, nonce and reference identities and the same guest and build.
Recompute the complete observations and the refused prerequisites.

```sh
python -m lab.restart_matrix runs/matrix --stopped-calibration
```

This audit returns neither a choice nor a stability verdict.
