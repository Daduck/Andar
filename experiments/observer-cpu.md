# 7b.2 · User and kernel CPU time

## Resolution check before timing

The last [eight-scan control](observer-groups.md#where-the-gap-occurred)
had three synchronous SQL gaps of 82.700 to 255.481 ms. Can process
counters distinguish spending extra CPU time in user mode from kernel
work charged to that same backend?

Before registering any SQL timing, use the reviewed stock packet and a
disposable 600,000-row fixture in the isolated x86-64 guest. For each of
sync and worker allow one warmup, four groups of eight untimed sums,
two CPUs, 512 MiB and 90 seconds. Require the exact answer, the same
backend at all five boundaries and the existing worker identity checks.
Do not change kernel settings. Keep all failed probes.

Read [Linux process fields 14 and 15](https://man7.org/linux/man-pages/man5/proc_pid_stat.5.html)
alongside the existing [scheduler counters](https://docs.kernel.org/scheduler/sched-stats.html).
The first counts time in user mode including PostgreSQL and libraries.
The second counts kernel execution charged to that task. Exclude child
counters and keep worker processes separate. Neither field identifies
the responsible function, physical host work or time asleep.

Require 100 clock ticks per second. Each component has a 10 ms step.
Under simple truncation, subtracting endpoints costs less than one
step per component. Comparing two intervals costs less than 20 ms per
component, and comparing those two changes can cost up to 40 ms.
Use whole-run endpoints or telescoping integer differences. Never
multiply the rounding allowance by four. Require both components to
advance across each probe and the sum of their deltas to agree with
scheduled backend CPU within 20 ms per group and per whole run. Check
the reported resolution against the earlier gaps. Truncation does not
bound sampling bias or kernel accounting error.

## Resolution result

The probe at 66fe5ff passed for both methods. In milliseconds the
backend readings were as follows. The last column is the largest
absolute discrepancy between the tick sum and scheduled CPU across
the four groups.

| Method | User | Kernel | Scheduled | Largest group discrepancy |
|---|---:|---:|---:|---:|
| sync | 580 | 10 | 590.1293 | 6.8941 |
| worker | 620 | 150 | 774.9484 | 6.1243 |

Three sync groups registered zero kernel ticks. This cannot exclude
sub-tick kernel work. The previous synchronous gaps were larger than
40 ms, so a clear difference may be detectable over 32 scans. This
does not guarantee a result for any particular pair.

## Protocol before timed capture

**Primary question.** Do additional user-mode ticks dominate in a
strict majority of synchronous pairs over 5%? Compare identical
stock builds. Use a single new [eight-scan matrix](observer-groups.md#fixed-schedule)
on one fresh boot. Preserve four cells, two profiles, three pairs,
restarts, 16 MiB shared buffers, one excluded warmup and all 32 scans.
Require same-boot width and untimed CPU group qualification, 144 host
boundaries, per-scan agreement, two guest replays, an independent
recount and ARM64 verification. Keep the two-CPU, 512 MiB, 900-second
and 128 MiB limits per cell. Do not retry measured pairs or time a
candidate. Keep previous reports separate.

For each pair whose absolute SQL change exceeds 5% of the first
member, orient all differences as slower SQL member minus faster.
Require scheduled backend CPU to increase by more than 20 ms.
Call the split user-led only if the user increase exceeds the kernel
increase by more than 40 ms. Use the symmetric rule for kernel-led.
Otherwise retain an unresolved pair in the denominator. A tie or no
synchronous failures gives no positive finding. Report worker-mode
pairs separately. Also report total user and kernel ticks by method
and read limit for every backend, even if timing is stable. Keep
I/O workers separate, including their first-sighting counters.

Enforce the probe reconciliation limit on every backend group and
whole member. Report the maximum residual. The thresholds are
resolution checks, not confidence intervals. The counters cover
client gaps and cold evictions. SQL sums cover execution only.
Do not attribute the split to specific functions or system calls.

## Reproduce

Use the [isolated guest and host watcher](observer-activity.md#capture-and-replay).
Keep the reviewed packet and private capture journal together. Run
the resolution check in a separate disposable guest before deciding
whether to collect any SQL timings.

```sh
python3 -m lab.cpu_modes sync runs/probe-sync runs/capture --run runs/binary-build/binary.tar
python3 -m lab.cpu_modes worker runs/probe-worker runs/capture --run runs/binary-build/binary.tar
```

In the measurement guest complete the [scheduler preflight](observer-scheduling.md#capture-and-replay)
and [width qualification](observer-widths.md#reproduce). Require exactly
`[16]` as the eligible buffer sizes and verify the width replay.
Use fresh roots. Reserve stdout for the duplex host protocol during
the second command.

```sh
python3 -m lab.exposure cpu-check runs/groups runs/capture --width-journal runs/million --run runs/binary-build/binary.tar > runs/groups.json
python3 -m lab.exposure cpu-stock runs/stock runs/capture --width-journal runs/million --group-journal runs/groups --run runs/binary-build/binary.tar
```

The timed stage recomputes both gates from raw inputs. A legacy
`group-check` journal cannot substitute for the CPU check.
Save the separate host transcript as `runs/host.log`. Replay twice
in the guest and again from the preserved archive on ARM64. Compare
the reports byte for byte, allowing only the terminal newline when
checking the provisional file. Recount directly from the raw records.
The independent reader uses the first and last backend counters
to check the sum of the four group differences.

```sh
python3 -m lab.activity runs/stock runs/host.log
python3 -m lab.exposure cpu-check runs/groups runs/capture --width-journal runs/million > runs/untimed.json
cmp runs/groups.json runs/untimed.json
python3 -m lab.exposure cpu-stock runs/stock runs/capture --width-journal runs/million --group-journal runs/groups --host-log runs/host.log > runs/review.json
python3 bench/observer/check_stock.py runs/stock runs/review.json runs/width.json --group-journal runs/groups --group-report runs/untimed.json --details > runs/check.json
```
