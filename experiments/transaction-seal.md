# 7d.7 - Arrival qualification and transaction-owned decisions

## Registration

Start at `a05bce3` after [0023](../docs/decisions/0023-process-admission.md).
The [earlier diagnostic](process-shadow.md#pacing-diagnostic) does not
qualify the new driver. No live page transfer, read substitution, pilot
guest or production database. Use the same three approved roles and
preserve activity checks, private evidence and the existing dashboard.

### Fresh arrivals

Test whether one sleep ending 300 us before each deadline when possible
can meet the [original normal bounds](process-shadow.md#bounded-measurement).
Keep absolute deadlines, 4 MiB payload, two processes, two reader lanes,
20,000 ranges/s, 2,048 offers per cell, 1/4/16 producers. At each depth
warm both variants, run two identical spinning controls (seed 900), then
five alternating pairs against spinning IPC, reference first on odd
seeds 1101 through 1105. No tuning after capture. The old width formula
repeats every 16 seeds. Use Gray order for the 16 groups in each 256
offer block and rotate by the block number for the new seeds only.
Check independence against all prior orders and balance by producer
and width. Every cell must still offer 17,408 pages.

The paced candidate must pass all 15 cells, with no losses, issue p99
at most 1 ms and all work complete within 5 ms after the last scheduled
arrival. Separate reserve and reader delay from issue. Keep reference
failures. Only compare matched work under the original A/A and paired
rules, using achieved rate and scheduled p99. Qualification is distinct
from a speed claim. Keep the 60 second child, 20 minute job, 256 MiB
journal and 512 MiB commit limits. Replay independently on the controller
and ARM64. Do not compare raw timing across machines.

### Source control

Test a one-page, frozen, synthetic heap on the pinned stock PostgreSQL
19.0 build from [7d.6](process-shadow.md#reproduction). Use the same
network-disabled disposable container, two CPUs, 512 MiB and 900 seconds.
Compare a queued reader and writer under ACCESS EXCLUSIVE with the
prior EXCLUSIVE observations. Move the final metadata decision inside
the transaction. Bind an issued identity to a specific transaction,
backend, relation, physical locator, boot and publication. Require a
complete verified prefix and a matching terminal outcome. Only a
committed receipt can survive. Test lock loss, aborted and committed
subtransactions, stale replay, changed sources, malformed results,
cancellation, hard exit, recovery and duplicates. Include an
owner-side mutation challenge. Any unguarded mutation, ambiguous
reply or stale admission blocks live use. Test SQL metadata only.

### Reuse and endurance

Require normal qualification and separately tested bounded continuous
reuse before starting a five-minute stage. Advance through 15 and 60
minutes only on success. Keep the [registered endurance limits](process-shadow.md#bounded-measurement)
including continuous deadlines, per-window checks and memory growth.
Stop on the first failure. Never restart a failed stage to replace its
result. A short proof of wrapping cannot qualify endurance.
Publish a new decision with remaining prerequisites and update the
[roadmap](../PLAN.md), [backlog](../BACKLOG.md) and permanent dashboard.

## Continuous protocol frozen after short qualification

At `06f32a7` the paced candidate passed 15/15. Test sustained service
in the same two processes. Reuse 2,048 descriptors in ordinal order.
Bind every state transition to the exact lap. A refused offer also
requires acknowledgement. If the preceding occupant has not finished,
abort without overwriting it. Retire on unknown state or death.
Use one two-second wrap check and one stopped-reader collision per
architecture before the first timed stage. Exercise the same byte
oracle and ordinal ticket on every lap. The checks are correctness
controls only.

Use 16 producers, two consumers, 50 us gaps and seed 1105 with no
deadline resets, including across one-second reporting windows.
Record each role's first and last ordinal, counts, width and producer
totals, identity checksum, delay bins and worst finish, then reconcile
both sides with an independently regenerated schedule. Keep the two
consumers' completion work separate. An exact boundary after 1 ms
allows at most 200 late starts per 20,000 offers. The last completion
per window must be within 5 ms after its last scheduled offer.
Require zero losses, no saturation, no skipped or duplicated work and
no outstanding leases at seal. Account for work still pending at each
window boundary. Keep the [memory limits](process-shadow.md#bounded-measurement)
and sample private commit during execution. Include all preallocated
aggregate storage in the budget. Stop on failure with at most one
additional full drain window under normal scheduling. Preserve the
failed window and exclude later drain work from qualification.
On success review the entire journal before launching another stage.
Use native Windows for timing. Keep the Mac for independent replay.
Do not reset deadlines, drop failed windows or mix the fixture with
SQL. A qualified synthetic window grants no authority to copy live data.

## Owner boundary amendment

The first stock run at `4908dfa` admitted a provisional owner result
despite a rolled-back tuple lock that changed the stopped page. It did
not commit that result. Keep this negative observation. Under the same
source budget repeat with a separate dedicated login required at both
entry points. Check the original session identity even inside a definer
function. Refuse an owner acting through a role switch. The privileged
owner remains a trusted administrator and is outside the proposed
application boundary. Remove unconsumed requests on transaction end
and verify zero retained requests. Test refusal on a stale transaction
before checking a bad locator in the offline reviewer. Neither control
can police a superuser or replace a byte oracle.

## Runbook

Use the [7d.6 setup](process-shadow.md#reproduction), clean isolated
checkouts, unique private journals and the machine lock. Keep native
measurement separate from validation. Use the role supervisor for
each stage and respect household priority. Each capture below requires
the previous gate. Replays without capture are portable. The seal probe
locks the machine itself. Never supply an untrusted build.

```sh
cargo build --locked --release --example page_queue
python -m lab.process_load runs/arrival.gz --qualify --capture
python -m lab.process_load runs/arrival.gz --qualify --decision
python -m lab.handoff
python -m lab.continuous runs/wrap.gz --capture 2
python -m lab.continuous runs/wrap.gz
python -m lab.window_probe runs/seal BUILD seal
python -m lab.window_review runs/seal --lock seal
```

For each allowed duration use `python -m lab.continuous JOURNAL --capture SECONDS`
on the Windows timing worker and `python -m lab.continuous JOURNAL` for
separate replay. Use 300, 900 and 3600 seconds in order. Never automate
progression from the capture exit code. A correctly recorded failure
also exits successfully. Check the duration, verdict, activity,
revision, checksums, independent replay and remaining budget.

## Fresh result

At `06f32a7` all three hosts reconciled 42 cells. The candidate passed
**15/15** at 20,000 ranges/s. All 261,120 offered pages matched. Maximum
issue p99 was 372.1 us, worst final tail 246.8 us. The earlier 10/15
remains a separate observation on a different order. No pair qualifies
a performance claim. The first depth has overlapping cost intervals
and the other two have excessive A/A drift. The sleep condition is only
relevant at 16 producers because each producer has an 800 us interval.

| Producers | Spin pass | Paced pass | Median paced issue p99 us | Reserve p99 us | Queue p99 us | Scheduled p99 us | A/A scheduled drift |
|---:|---:|---:|---:|---:|---:|---:|---:|
| 1 | 5 | 5 | 0.1 | 1.5 | 0.3 | 48.5 | +1.68% |
| 4 | 5 | 5 | 0.1 | 1.5 | 0.3 | 50.6 | -11.00% |
| 16 | 2 | 5 | 311.9 | 3.3 | 96.5 | 333.9 | +10.31% |

At depth 16 median producer CPU was 1,640.625 ms for spin and
234.375 ms for paced. Scheduled p99 includes late starts. The median
spinning issue p99 alone was 1,134.7 us. CPU time includes spin and
setup and can exceed wall time. No inference about SQL throughput.

## Source result

The stock control uses a synthetic one-page frozen relation. The
verifier can invoke only the fixture's issue and finish operations on
the guarded objects. It cannot read or change the source directly.
ACCESS EXCLUSIVE excludes concurrent plain reads as well as writes
and maintenance. This is a material availability cost. The experiment
uses one serialized source with a noncycling, noncached sequence,
backend, postmaster start time, transaction ID, relation and locator.
The sequence advances on consumption so a savepoint rollback cannot
restore the right to finish. A transaction-end trigger discards unused
requests. Making the constraint immediate prevents a seal.

The first version (`4908dfa`) rejected an altered physical locator but
allowed an owner-side provisional decision after rollback of SELECT FOR
UPDATE. The stopped bytes changed. The provisional receipt rolled back.
Preserve that run and review it with `--lock original-seal`.
The restricted repeat (`fffc205`) refused issuance for both the owner
and the owner after SET ROLE. A changed owner page still produced no
receipt. The reviewer checks the distinct ordered outcomes, original
stock archive and receipt digest.

Both controls blocked a plain reader, writer and VACUUM during each
pending termination trial. Cancellation and backend crash preserved
only the two intended commits. Duplicates, lost locks, stale transactions,
superseded publications, rejected prefixes, nulls and replay after
rollback were refused. The repeat ended with zero pending rows and the
original sum of 35,350. This checks an isolated metadata protocol.
The SQL arguments stand in for verification and terminal results. They
are not independent byte evidence. Frozen catalog statistics can be stale.
The owner remains trusted and no guarantee extends to a superuser.

## Reuse result

At `fe91162` one producer and one reader own a given ordinal modulo
2,048 across all laps. The reader releases its tickets before publishing
the lap-specific acknowledgement. The producer acquires that exact
state before publishing again. It exits with code 78 on collision.
The two-second checks exercised 40,000 offers per machine. On both
architectures a parked reader forced refusal at wrap. The initial local
harness tried to kill a reader already exiting on revocation. Corrected
the test to require that exit. Fresh controls passed ownership checks.
The timing worker lost zero requests. The controller refused 194 and
ARM64 refused 22. These unqualified correctness controls establish no
portable timing result.

Histograms use upper bounds 10, 50, 100, 300, 1,000 and 5,000 us and
an overflow bin. The 1 ms decision uses exact bin counts. Check counts
and ordinal-weighted page totals against a separately regenerated
schedule by actor. The same check applies to acknowledged refusals.
These summaries detect accounting drift and do not reconstruct bytes.
The Rust reader still inspects every word. Window storage is allocated
before the first deadline. Private samples exclude the external supervisor.
Compare the largest in-flight private sample in each boundary minute.
Include final formatting in the peak budget.

## Endurance result

**Two stages passed. The hour trial failed in second 764.** Use
`fe91162` for the timed binary and `7a0ddec` for final offline review.
All three roles reconciled the worker journals. The controller and
ARM64 independently regenerated identical summaries and failure
details, including the two earlier passes. Each staged job exited
normally and passed its activity check. No failed stage was repeated.

At 20,000 ranges/s each complete second offered 170,000 synthetic
pages. Include the first failure and exclude the subsequent drain.
Each pair below gives the mean and worst one-second value. Occupancy
is the maximum sampled at reservation. The atomic peak agreed in all
three jobs. Delay measures completion after the last scheduled offer
of the second. Pending counts requests finishing after its boundary.

| Target | Seconds counted | Pages matched / offered | Starts over 1 ms | Occupied slots | Finish delay (us) | Pending |
|---|---:|---:|---:|---:|---:|---:|
| 5 min | 300 | 51,000,000 / 51,000,000 | 0.81 / 24 | 108.76 / 347 | 110.26 / 586.4 | 1.61 / 7 |
| 15 min | 900 | 153,000,000 / 153,000,000 | 0.53 / 24 | 101.07 / 369 | 113.18 / 476.4 | 1.74 / 8 |
| 60 min | 764 | 129,879,532 / 129,880,000 | 0.77 / 100 | 103.13 / 512 | 117.85 / 436.1 | 1.73 / 8 |

| Target | Private change (bytes) | Peak commit bound (bytes) | Producer / reader CPU seconds | Pending mean, first / last 60 s |
|---|---:|---:|---:|---:|
| 5 min | -110,592 | 12,837,888 | 431.05 / 596.91 | 1.83 / 1.60 |
| 15 min | -86,016 | 19,252,224 | 1,208.66 / 1,791.58 | 2.25 / 1.53 |
| 60 min | -45,056 | 31,757,312 | 1,055.94 / 1,524.73 | 1.75 / 1.95 |

CPU totals sum thread time including spin, setup and any drain. The
memory series also includes drain. Each passing window finished before
the following window's end. Small boundary counts represent overlap.
The larger commit bound includes preallocated reporting space for the
requested duration. The incomplete trial says nothing about hour-long
memory growth.

### First failure

Run `python -m lab.continuous JOURNAL --summary` for the minute maxima
and `python -m lab.continuous JOURNAL --failure` for the first failed
second by actor. The latter returns null if every window passed. Check
the full verdict separately for overall memory and saturation limits.
Both views validate the full record, including the drain. The later
audit checks each lane's completion counts at all latency cutoffs
against the writers' issue and reservation counts and the readers'
service times. A reader cannot finish before publication. This is a
necessary aggregate check. It cannot reconstruct individual events.

Second 764 reached capacity. The two lanes reported 29 and 25 refusals
covering 242 and 226 pages. All 468 misses were accounted for. The
window ended 42.2 us after the last deadline with no pending reads.
Second 765 matched 170,000 pages and was excluded as drain. A late
reader or subsequent recovery cannot turn a refusal into a match.

There were 100 starts over 1 ms (limit 200), including 19 over 5 ms
across all 16 producers. Of the 106 completions over 1 ms, 21 exceeded
5 ms from the scheduled arrival. The 5 ms gate concerns completion
relative to the **last** deadline of the window. All reservation
times were at most 50 us. Only one reader service interval exceeded
50 us. The `secondary_over_50us` counter measures reservation for
writers and service after receipt for readers.

Delayed producers catching up together could explain the saturation.
The one-second histograms do not order the delays, occupancy and
refusals. They cannot establish a scheduler pause, a slow reader or
a capacity requirement. Retain the 4 MiB limit for the next diagnostic.
See [0024](../docs/decisions/0024-endurance-admission.md).
