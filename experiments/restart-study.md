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

## Physical stop

The `11f9eb6` capture stopped in calibration slot two. All three
guest starts were distinct. The controller and ARM64 replays using
`a81a3ac` agreed byte for byte (SHA-256
`a269be9f13548d497eb8ce1f0c744cda3f7821ecd02716c8b533c68dec7a8b14`).
The VM shut down after each attempt. The probes did not count.

| Slot | Arm | Attempt | Receipts | Complete members | Outcome |
|---|---|---:|---:|---:|---|
| 1 | A | 1 | 72 | 24 | Complete, both guest replays matched |
| 2 | B | 1 | 69 | 22 | Busy at end of cold member 11, 50% host CPU |
| 2 | B | 2 | 32 | 10 | Busy before stream member 11, competing process |

Both refusals reported competing processes. The first coincided with
50% host CPU and the second with 32%. The 40% end rule in the captured
watcher applied only in controller mode. The remote invocation used
the activity script instead and even recorded a clear end at 86% in
the first refused attempt. CPU is a correlate, not the recorded cause.
Neither had a completion receipt. Preserve
both, exclude both, never combine fragments. No selection or holdout
followed in this study. [7c.2b](quiet-window.md#validation) and
[7c.3](forward-confirmation.md#physical-result) used entirely new boots.

The complete A boot executed 768 timed queries. Its six cold drifts
were 2.17%, 1.18%, 0.52%, 1.68%, 0.80% and 0.01%. Stream drifts
were 4.60%, 2.62%, 2.51%, 4.60%, 0.36% and 0.18%. Cold pair zero
differed by 35.775 ms, with 5.686 ms in the first eight scans and
30.089 ms in the other 24. Scheduled CPU differed by 35.197 ms and
queue delay by 0.538 ms. One extra read call returned 8 KiB in the
first member. No throttling or worker births were reported. All 173
host boundary samples reported 4008 MHz. These samples cannot resolve
guest frequency changes. No OS cache residency or hypervisor scheduling
signal establishes a cause. The earlier 14.13% excursion did not recur
on this boot. There is no estimate of the pause effect.

### Decision

Retain the 5% limit and the [original failed control](forward-units.md#physical-result).
The next prerequisite is a separately reserved quiet window and a
preflight that observes competing work over the expected duration of
a boot. Distinguish the kind of refusal without exporting process
names. Require a new registration before another calibration. Do not
reuse this A boot or relax admission to complete a schedule.
