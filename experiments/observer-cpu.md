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
