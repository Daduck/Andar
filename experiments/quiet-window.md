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

## Validation

| Boot | Profile | Drift by pair in order (%) | First pair SQL ms, scans 1–8 / 9–32 | CPU ms | Queue ms |
|---:|---|---|---:|---:|---:|
| 1 | stream | 0.395, 0.631, 0.507, 1.414, 0.394, 0.852 | -4.990 / -1.189 | -6.508 | +1.001 |
| 1 | cold | 0.860, 0.482, 0.844, 0.367, 2.411, 0.050 | +3.464 / +10.320 | +13.823 | -0.108 |
| 2 | stream | 0.246, 1.084, 0.034, 0.239, 1.781, 0.774 | -13.069 / +16.930 | +3.850 | +0.059 |
| 2 | cold | 0.485, 1.629, 1.152, 0.134, 1.322, 1.614 | -5.977 / -1.964 | -8.447 | +0.730 |
| 3 | stream | 1.119, 0.130, 1.588, 2.918, 0.117, 0.102 | +11.395 / +6.069 | +17.493 | +0.067 |
| 3 | cold | 0.306, 0.268, 1.548, 0.337, 1.537, 1.647 | +1.993 / -7.029 | -6.174 | +1.094 |
| 4 | stream | 1.351, 3.053, 0.109, 0.451, 1.223, 4.599 | -13.718 / -7.768 | -19.517 | -3.317 |
| 4 | cold | 2.268, 3.199, 0.628, 1.417, 1.618, 2.331 | +6.692 / +29.888 | +36.383 | -0.176 |
| 5 | stream | 0.614, 1.778, 0.144, 1.410, 0.633, 0.792 | +4.331 / +5.302 | +9.748 | -0.018 |
| 5 | cold | 1.395, 3.502, 0.022, 1.112, 0.562, 2.526 | +0.404 / +22.292 | +23.014 | +0.268 |
| 6 | stream | 2.999, 0.568, 0.601, 0.060, 0.730, 1.760 | -6.255 / -42.086 | -48.376 | -0.060 |
| 6 | cold | 0.121, 0.737, 2.665, 1.846, 1.215, 1.880 | -0.008 / -1.964 | -1.723 | -0.285 |

| Boot | Samples | Maximum gap ms | Min free MiB | Observer % of one core | Starts / exits | VM read / written KiB |
|---:|---:|---:|---:|---:|---:|---:|
| 1 | 342 | 181 | 15806 | 8.80 | 19 / 18 | 168 / 58440 |
| 2 | 627 | 204 | 15977 | 7.40 | 72 / 67 | 176 / 59624 |
| 3 | 624 | 208 | 15895 | 7.85 | 41 / 38 | 112 / 56952 |
| 4 | 347 | 189 | 16027 | 8.71 | 55 / 57 | 112 / 56708 |
| 5 | 627 | 203 | 16055 | 7.67 | 57 / 50 | 112 / 57788 |
| 6 | 630 | 209 | 16059 | 7.77 | 41 / 40 | 180 / 57492 |

Boots 5 and 6 used B after the choice in `3e667b0`. All 12 cold
pairs and both first stream pairs passed the unchanged 5% limit.
The other ten stream pairs are diagnostic. SQL, scheduled backend CPU
and run queue deltas are for pair zero only, second minus first.
On boot 5, scans 9–32 account for 22.292 of 22.696 ms of cold drift.
The CPU delta was +23.014 ms and the queue delta +0.268 ms.
The data neither isolate a restart effect nor explain the earlier
14.13% outlier. Both schedules also passed all calibration controls.

All 144 members, 4,608 measured queries and 432 receipts passed.
All answers and page profiles matched. No I/O worker birth or
throttling was recorded. Cold backend read counters spanned
141,622–141,623 calls, a difference of 8,192 returned bytes.
Stream had 124,704 calls per member. Host frequency readings were
constant at 4,008 MHz. Physical disk rates remained unavailable.
The table reports VM process logical I/O and includes each opening
sample. No competing work triggered a refusal. Each VM shut down.

Two guest replays per boot matched capture. The independent recount
passed. Windows x86-64 and macOS ARM64 reproduced the same canonical
six-boot report, SHA-256 without a trailing newline
`152db1315b1171f13b4d5c0327344bac0b837175ee0f5680220f528135863563`.
Qualify B only for a [new forwarding study](forward-confirmation.md).
These controls concern stock sync-8 on this placement.
