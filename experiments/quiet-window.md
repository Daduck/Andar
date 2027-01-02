# 7c.2b prerequisite: host observation

Hypothesis: a continuous admission window on the dedicated x86 host
can expose competing jobs missed by the initial idle check. This is
a feasibility diagnostic. It cannot establish SQL stability. Preserve
the [stopped study](restart-study.md#physical-stop) and all deferrals.

## Registration before observation

The previous complete calibration took 303 s including shutdown.
The longer interrupted attempt took 353 s. The previous sync-8
forwarding unit took 523 s. Use a fresh 600 s window with the VM off
before starting a new study. Reserve this host for one experiment.
Observe desktop activity, the existing competing process list by
category, VM presence, process starts and exits, available physical
memory, total CPU and physical disk bytes. Process snapshots cannot
see every short-lived process. Disk rates describe host totals and
cannot attribute guest reads. Do not retain names, arguments or PIDs.

Use the existing supervisor, ten minutes of household inactivity and
the usual capacity and competing work checks. Sample after each 150 ms
wait. Require no gap over 500 ms, no competing job, known inactivity,
at least 11.5 GiB available throughout and less than 25% aggregate CPU
over each consecutive five-second interval including the final
remainder in the last interval. Disk counters are diagnostic. Mark
missing counters unknown. Require observer CPU at most 25% of one
core over the full window. Retain the timing and cost of the observer.
Stop immediately on refusal. Bound the journal to 4 MiB. Compare
against the admission-only snapshot at launch. No SQL or heavy work
is allowed in this window. A refusal defers work before any trial.
Recheck admission before each boot and monitor each member.

The window is valid only for a contiguous reservation. Requalify
after activity, other work or an interruption. A clean window permits
registration of a new calibration subject to independent review.
It cannot promote a setting or qualify live bytes.
