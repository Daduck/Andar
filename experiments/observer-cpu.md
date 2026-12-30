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

### Replaying a rejected start tick

If strict replay stops at `ambiguous worker birth`, retain that error
and the original archive. On the measured host and on a second machine,
verify the width, untimed report and independent host log as above.
Reproduce the rejection before attempting these offline commands.

```sh
python3 -m lab.exposure cpu-stock runs/stock runs/capture --width-journal runs/million --group-journal runs/groups --host-log runs/host.log --diagnose-ties > runs/rejected.json
python3 bench/observer/check_stock.py runs/stock runs/rejected.json runs/width.json --group-journal runs/groups --group-report runs/untimed.json --details > runs/recount.json
```

This mode requires at least one new worker whose start tick equals
the previous snapshot's closing tick. Earlier starts, missing workers
and changed identities still fail. The first sighting retains lifetime
counters with a null start offset. Do not assign those counters to a
specific group. The next reading can provide a delta for that identity.
Both readers require a rejected verdict and count ties independently.
The option cannot collect new measurements or qualify a control.

## Result

**Rejected.** At e9b3cd4 the guest completed all 24 stock pairs.
One of seven new I/O workers had the same start tick as the close
of the scan 8 snapshot. The first member of worker 8 KiB cold pair 3
first showed worker 4 at scan 16. Its lifetime scheduled CPU was
5.6793 ms, with zero user and kernel ticks. The snapshot cannot place
that start on one side of the earlier boundary. Keep the 5.6793 ms
separate from group deltas. The pair stayed within 5%.

Two other host jobs were observed during untimed setup. The timed
blocks had 144 matching receipts with 868 samples and a maximum gap
of 204 ms. No group recorded CPU throttling. All 256 untimed and
1,536 timed read counts matched the width reference. No pair was
retried. No candidate was timed. The results below describe the
rejected archive. They do not qualify the observer.

### SQL change

Percent change from first member to second. Five pairs exceeded 5%.
The median absolute change was 2.098%. The first eight scans accounted
for at least half the gap in two of the five.

| Method | Limit KiB | Profile | Pair 1 | Pair 2 | Pair 3 |
|---|---:|---|---:|---:|---:|
| sync | 8 | stream | -5.635 | +2.193 | -1.237 |
| sync | 8 | cold | +2.083 | -0.695 | -0.293 |
| sync | 128 | stream | +2.113 | -0.487 | +0.830 |
| sync | 128 | cold | +0.018 | -0.846 | +0.059 |
| worker | 8 | stream | -13.574 | +2.247 | -7.499 |
| worker | 8 | cold | -0.022 | -0.598 | -2.842 |
| worker | 128 | stream | -2.145 | -19.630 | -3.695 |
| worker | 128 | cold | -0.709 | +16.353 | -2.760 |

### Backend CPU

Slower minus faster in milliseconds, using all 32 scans. The user
and kernel columns refer to the database backend alone.

| Method | KiB | Profile | Pair | SQL | Scheduled CPU | User | Kernel | Larger increase |
|---|---:|---|---:|---:|---:|---:|---:|---|
| sync | 8 | stream | 1 | 94.171 | 93.812 | +80 | +10 | User |
| worker | 8 | stream | 1 | 481.234 | 485.619 | +80 | +420 | Kernel |
| worker | 8 | stream | 3 | 264.821 | 265.017 | -10 | +270 | Kernel |
| worker | 128 | stream | 2 | 717.623 | 427.386 | +150 | +270 | Kernel |
| worker | 128 | cold | 2 | 599.326 | 540.647 | +470 | +80 | User |

The numerical majority rule for sync is true for **one of one**.
The rejected run and single observation leave the hypothesis open.
Three of four worker-mode gaps showed a larger kernel increase.
The largest SQL gap exceeded the extra scheduled backend CPU by
290.237 ms. Backend queue time fell by 125.892 ms in that pair.
These counters cannot explain the whole change or name a system call.

Across each cell's 12 timed members, one tick represents 10 ms.
The maximum absolute residual includes 48 eight-scan groups and
12 full members per cell. The untimed maximum was 12.5048 ms.

| Method | KiB | Backend user ticks | Backend kernel ticks | Maximum residual ms |
|---|---:|---:|---:|---:|
| sync | 8 | 1,739 | 226 | 11.8141 |
| sync | 128 | 1,573 | 167 | 16.6795 |
| worker | 8 | 2,123 | 2,283 | 18.0195 |
| worker | 128 | 1,998 | 1,079 | 13.9957 |

An exploratory check suggests a question about where work occurs.
In worker mode the 128 KiB cell had fewer backend kernel ticks than
the 8 KiB cell, while separate I/O workers recorded more (1,331 vs
1,113). Worker totals include first-sighting counters once. The tied
worker contributed zero ticks at first sight. The two limits were run
in fixed order, so this cannot establish a benefit from either limit.
Do not add worker CPU to SQL elapsed time.

### Independent verification

The x86-64 guest and ARM64 verifier at bfc3335 reproduced the strict
rejection from the e9b3cd4 archive. Both found one tied worker and
agreed on all 144 host receipts. The guest reproduced the rejected
report twice, byte for byte. The independent recount checked raw SQL,
first and last CPU counters, intervening samples and worker identities.
Both machines produced these SHA-256 values including terminal newlines.

| Report | SHA-256 |
|---|---|
| Width | `49ae7ce2a64a237a5203d4e241f2de10f45fadb17e2096d6e51bca0b8bcd8939` |
| Untimed CPU | `7ccb47e6246327b08f3ea3c24b872eb80681f2bb2bea15cf030d69e743e11b41` |
| Rejected CPU | `e8e63c37bcb50abf3d47043406ae35cf626db00649c7c344d1565d3ee71a947d` |
| Independent recount with details | `e354568f63c5937c0df825c2bf6bedea693a4c74a4e1f174c7f3ab33edb59da0` |
