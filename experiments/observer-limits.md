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
