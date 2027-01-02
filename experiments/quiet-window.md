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

## Capture and replay

Stage `bench/observer/window.ps1` and `HostLoad.cs` together in the
supervised job directory. Use the approved activity script and idle
threshold. Require a successful supervisor exit and the original file
hash. The six-second transport smoke uses `-Probe` on capture and
`--probe` on replay. A probe cannot qualify a window.

```powershell
.\window.ps1 -ActivityScript $activity -IdleMinutes 10 -Journal $journal
python -m lab.window $journal --idle-minutes 10
```

For the guarded cell, stage the same counter source next to
`watch.ps1`. Supply `-ObservedVm` with the verified sole VM process ID,
`-Frequency`, `-Cost` and `-Unit`. In addition to the unmodified guest
channel, save each original receipt and all contributing counters
(including the start point) in `host.log.load`. Match the previous
endpoint across the begin and end boundaries. Observe processes anew
at each sample. A short-lived job entirely between snapshots remains
invisible. Report starts and exits as observed PID set changes only.
Count VM logical I/O separately from host disk rates. No interpretation
as bytes read from the physical device by the SQL statement.

Reject missing activity or VM evidence, observed competitors, gaps
over 500 ms, less than 3 GiB available with the VM running, or an end
interval with unmeasurable CPU or rounded CPU over 40%. This last rule
now applies to observed remote units too. The VM-off window retains
the stricter admission requirements above. Probes do not run SQL.
The observer reports cumulative process CPU, including the desktop
probe and channel servicing. Its CPU cost is not a causal estimate
of the change in SQL latency.

Bind the digest of the accepted window with `--window-sha256` on
both capture and guest replay in [the restart procedure](restart-study.md#capture-and-replay).
Preserve `window.log` in each attempt directory along with `host.log.load`.
Use `--idle-minutes 10` on `lab.restart_matrix` for every observed
matrix, including stopped calibration and locked validation. Require
a new clean window after a refusal. Legacy runs cannot supply observed
boots. A missing or malformed sidecar stops the study.
