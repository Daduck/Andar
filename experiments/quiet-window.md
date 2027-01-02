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

## Admission result

On 2027-01-02 at 00:27 UTC the supervised window on the dedicated
x86 host passed at revision `97780a6`. Across 3,503 samples in
600.097 seconds the largest gap was 182 ms, peak interval CPU was
10.723% and minimum available RAM was 18,803 MiB. Observer CPU was
40.375 seconds (6.73% of one core). All host disk rates were unknown.
There were 222 observed process starts and 217 exits. None triggered
a refusal. This establishes eligibility for this reservation only.
The supervisor exited successfully. The controller and ARM64 verifier
produced identical canonical audits of window SHA-256
`8abcecaebb14387c8bff5334d61d62cb61639cdcd883698e20976144f6bc1401`.

## 7c.2b registration

After independent replay of the full window, use measurement revision
`0651989` on all six fresh boots. Use one uninterrupted host reservation
for the study. Recheck household inactivity, jobs, RAM, CPU and disk
before every launch. Defer on uncertainty. Repeat the full preflight
after a refusal or a break in the reservation. Preserve each attempt,
including external counters, guest logs and shutdown status.

Repeat the [7c.2 protocol](restart-study.md#registration) unchanged
apart from the registered Windows observations and admission checks.
The hypothesis is that a two-second pause reduces carryover. Compare
only the stock A and B schedules. Use the same fixed image, data,
split masks, 16 MiB, concurrency 16, sync-8, warmup and all 32 timed
queries per member. No forwarding. Stream then cold, six pairs each,
24 members, 72 receipts and 768 timed queries per boot. Record CPU,
queueing, worker births and scans 1–8 separately from 9–32. Preserve
the original time, memory, CPU and output budgets per container.
Require two identical guest replays, SQL and scheduler recounts and
matching complete controller and ARM64 results.

Calibrate in A B B A order. Choose B only for a strictly smaller
worst cold first-pair drift and no increase in failed cold pairs.
Otherwise retain A. Freeze the four report hashes and choice before
two independent holdouts. Require each holdout's first stream pair
and every cold pair within 5%. Report every stream result. Never
replace a completed measurement. Allow one replacement per slot
only after a documented external refusal. Stop on repeated refusal,
evidence failure, budget violation or unstable validation. No old
result contributes. A pass permits separate registration of a
complete 7c.3 under [0016](../docs/decisions/0016-range-observer.md#after-the-stock-stop).
Live 7d remains blocked.

## Calibration and lock

Four fresh boots at `0651989` completed all 96 members and 288
receipts. Before the fourth launch an SSH activity inspection timed
out. No VM started and no measured trial was replaced. The new
600.118 s window passed with 3,504 samples, 188 ms maximum gap and
10.303% peak interval CPU. Both reviewers agreed on its digest
`6d9b31adc6c40681bf2c4f6e06749e5fd64821a8a314a48273f126111afca22a`.
The original staged inputs were retained separately.

| Boot | Schedule | Cold first pair drift | Cold maximum | Stream maximum | Cold first pair delta ms, scans 1–8 / 9–32 |
|---|---|---:|---:|---:|---:|
| 1 | A | 0.860% | 2.411% | 1.414% | +3.464 / +10.320 |
| 2 | B | 0.485% | 1.629% | 1.781% | −5.977 / −1.964 |
| 3 | B | 0.306% | 1.647% | 2.918% | +1.993 / −7.029 |
| 4 | A | 2.268% | 3.199% | 4.599% | +6.692 / +29.888 |

Deltas use the second member minus the first. All SQL checks passed.
No cold pair failed in either arm. The registered worst first cold
pair favors B, so freeze the two-second pause before validation.
This selection cannot establish a causal mechanism or stability.
The controller and ARM64 reproduced the canonical report SHA-256
`76803e1f54a449650d612acc4e826b211076a9f19540084a7f3b7e2b71b9f09f`.
The independent choice file binding all four reports has SHA-256
`c9129b061383cdece6431a1101deb0821d323699704c9f847347b1fa18770989`.
