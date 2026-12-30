# 7b.2 · Worker boundaries and read limits

## Before capture

The [rejected CPU study](observer-cpu.md#result) left two questions.
Can the client avoid requesting new work in the tick in which a
snapshot closes? Does a larger read limit shift kernel CPU from
the backend towards I/O workers when order is balanced?

**Boundary check.** With the client paused after warmup and every
eight scans, enumerate process identities twice. Require identical
role, PID, parent and start tick. Record the close tick after the
second enumeration. Wait for a later tick before letting the client
proceed. Check the release against the next snapshot. This extra
pause can change behavior. Use it only for untimed diagnostics.
Keep the existing requirement that a newly seen worker started
strictly after the preceding close. The first reading covers its
lifetime. Take deltas from then on. The guard cannot prevent
independent worker creation, resolve old ties or see a process
that starts and exits entirely between snapshots.

Test both readers with starts one tick before, on and one tick after
close, changed membership during enumeration, missing identities,
an unchanged release tick and overlapping snapshots. Require a live
preflight with the disposable 600,000-row worker fixture, 32 untimed
scans and five boundaries, within 90 seconds. Then require a fresh
[million-row reference](observer-widths.md#reproduce) on the same
boot with 16 MiB eligible. Match its per-scan page counts. Preserve
any failed preconditions and abort on ambiguous data.

**Fixed schedule.** One supervised x86-64 guest, reviewed stock
PostgreSQL 19, default I/O worker scaling, 16 MiB shared buffers.
Use four separate cells. In each, run three pairs per profile
(stream then cold). Start each member on a new server. Alternate
which limit comes first across pairs in each profile. Start cells
1 and 3 with 8 KiB and cells 2 and 4 with 128 KiB. Each profile has
six pairs per order. Keep one excluded warmup, all 32 scans and the
answer. Require 144 ordered host receipts, 240 complete boundaries
and 1,536 matched scans. Keep two CPUs, 512 MiB, 900 seconds and
128 MiB of output per cell. No SQL timing, candidate, retry of
measured pairs or pooled results from earlier experiments.

**Primary comparison.** For each pair subtract 8 KiB from 128 KiB
regardless of order. Use full-member integer kernel ticks, separately
for backend and all I/O workers. For workers include each first
lifetime reading once and each subsequent difference once. Report
user ticks, worker counts, first sightings, scheduled CPU and
throttling separately. Never add process CPU to elapsed SQL time.

At 100 Hz require a backend decrease greater than two ticks and
an aggregate worker increase greater than the sum of the two final
worker counts, in the same pair. This conservative resolution check
allows one tick per process interval under simple truncation.
It does not bound sampling error. Count every pair including small
or opposite changes. Require at least four of six joint changes in
**each** profile and order to support the proposed shift. Report
medians by profile and order. A failure leaves the mechanism open.

Require strict raw replay twice in the guest, an independent reader,
and matching ARM64 verification. Any incomplete study remains
excluded. Even a positive diagnostic cannot qualify timing, justify
a default limit or unblock 7c.

## Reproduce

Use the [supervised channel](observer-activity.md#capture-and-replay)
and fresh private roots in the isolated guest. Use a clean checkout
and the reviewed stock packet. Run the preflight, then the
[width study](observer-widths.md#reproduce) including independent
verification and a byte-identical replay. Run all checks serially.

```sh
python3 -m lab.cpu_modes worker runs/probe runs/capture --fenced --run runs/binary-build/binary.tar > runs/probe.json
python3 -m lab.exposure million runs/million runs/capture --run runs/binary-build/binary.tar > runs/width.json
python3 bench/observer/check_widths.py runs/million runs/width.json
python3 -m lab.exposure million runs/million runs/capture > runs/width-copy.json
cmp runs/width.json runs/width-copy.json
```

The following command reserves stdout for the duplex host checks.
Each cell has its own nonce. Each receipt names the active limit.
The per-member settings, page counts, process identities and exact
answer must match before the provisional report can be written.

```sh
python3 -m lab.limits runs/stock runs/capture runs/million runs/probe --run runs/binary-build/binary.tar
```

Copy the external transcript as `runs/host.log`. Use the limit-specific
replay because the earlier stock control has a different ticket order.
Replay the complete raw archive twice and compare the results with
the provisional JSON, allowing its missing terminal newline. Verify
the same archive on ARM64. Compare reports, never raw machine speeds.

```sh
python3 -m lab.limits runs/stock runs/capture runs/million runs/probe --host-log runs/host.log > runs/review.json
python3 -m bench.observer.check_limits runs/stock runs/review.json runs/width.json runs/probe runs/host.log > runs/check.json
```

The first reader sums four groups of changes per member. The second
uses the endpoints directly. For a worker present at warmup it
subtracts the warmup reading. For a later arrival it uses only the
last lifetime reading. Both require continuous identity after first
observation. Each pair remains in the order in which it was observed.

## Result

The untimed study at 34aeb46 met the registered criterion in **22 of
24 pairs**, including at least five of six in each order and profile.
At 128 KiB the backend spent less CPU time in kernel mode while the
I/O workers generally spent more. This describes CPU accounting on
one guest. It does not show that the same work migrated between
processes, identify a system call or establish a SQL speedup.

The table shows median paired changes in kernel ticks per 32 scans
(128 KiB minus 8 KiB). Each tick represents 10 ms. The final column
counts pairs that cleared both resolution thresholds.

| Profile | First limit KiB | Backend | I/O workers | Both |
|---|---:|---:|---:|---:|
| Stream | 8 | -95 | +22 | 6/6 |
| Stream | 128 | -98 | +23.5 | 5/6 |
| Cold | 8 | -103.5 | +25.5 | 6/6 |
| Cold | 128 | -110 | +21.5 | 5/6 |

Across all 24 pairs the median backend change was -985 ms and the
median I/O worker change was +235 ms. The backend decrease exceeded
two ticks in every pair. In the two exceptions to the joint pattern,
worker kernel time fell by five ticks in one cold pair and rose by
only two ticks in one stream pair. Both ran the wider limit first.

### Snapshot coverage

The preflight passed. Both enumerations agreed at all 240 stock
snapshots. The client resumed one or two ticks after each close.
All 11 new worker starts were strictly later than the previous close,
including one just one tick later. Two shared a tick with the client
release. Their order relative to that release is unknown. The boundary
is the closed census, so both belong to the subsequent interval.
No earlier tie was reclassified. First sightings by group numbered
2, 3, 4 and 2. No group recorded throttling. Maximum backend CPU
reconciliation error was 14.3309 ms, within the 20 ms limit.

The host recorded 1,183 samples across 144 matching receipts. Its
largest gap was 212 ms. All 1,536 stock page counts matched their
references. Each stream member read 124,704 pages and each cold
member read 141,600.

### Exploratory checks

All 11 starts occurred in five members at 8 KiB. Of the five affected
pairs, three met the joint criterion. All 19 pairs without observed
growth met it. Worker creation alone cannot account for this pattern.
These subgroups were selected after capture and remain descriptive.

Summing kernel ticks across backend and I/O workers within each member
gave a decrease in all 24 pairs, with a median pairwise decrease of
765 ms. The wider limit also had lower total scheduled CPU in all
24 pairs. Process times can overlap, and other tasks are outside the
sum. The extra sampling pause also affects execution.

| Limit KiB | Backend user ticks | Backend kernel ticks | Worker user ticks | Worker kernel ticks |
|---|---:|---:|---:|---:|
| 8 | 4,181 | 4,616 | 1,467 | 2,145 |
| 128 | 3,909 | 2,201 | 766 | 2,643 |

Each row totals 24 members. In the separate instrumented reference,
the same page counts required 41,611 stream and 47,232 cold read
completions at the wider limit, versus 124,704 and 141,600 at 8 KiB.
The largest completion was 24 KiB. These counts suggest that fewer
requests could matter. The stock pairs provide page counts only.
They cannot confirm the exact request mix or physical device traffic.

### Verification

The guest replayed the raw journals twice and matched the provisional
report. The ARM64 verifier reproduced all four files byte for byte and
matched the external host transcript. Its independent reader rejected
four separate altered copies with a changed read limit, a changed
kernel tick, a reversed verdict and a truncated host transcript.
These SHA-256 values include the final newline.

| Report | SHA-256 |
|---|---|
| Preflight | `0e3adc2a1dd47c893fbe806efddf1a2b66916d56b91a5f90aaa252defe9b14c0` |
| Width | `46f64235f767f183692af6c469635db7bab9cc993691cabb65ea0ed79f9fedf5` |
| Stock limits | `2092c32248f72375f412415a88e3ffa4eef3ac72bbf440dd996358e8168ba02f` |
| Independent recount | `c797a796320d116c0f3d8e6ca4e3a2f2f547db856d2fdf0c87a49c28fd179e73` |
