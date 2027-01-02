# Process-shared page experiment (7d.6)

## Registration

At `69a66b1` the [threaded reference](scheduled-shadow.md#normal-coverage)
qualified 15 short synthetic runs. The PostgreSQL worker completed all
222 pages outside the initiating process. Test whether a bounded handoff
can survive that separation. Live bytes remain forbidden under
[0022](../docs/decisions/0022-scheduled-admission.md). Follow the
[execution plan](../docs/7d6-plan.md).

### Ownership and failure

Use a fresh private mapping per generation, a single writer per offer,
a fixed table of 2,048 descriptors and a pool of 512 independently
claimed 8 KiB pages. One reader lane owns each offer. Keep the 7d.4
exact policy. Compare the consequences of private partitions and fixed
slots against the [previous screen](scheduled-shadow.md#frozen-choice).
A fixed 16-page slot pool can hold only 32 requests. A floor per owner
strands capacity. Retain the simple shared allocation until measured
evidence justifies another policy. A wrapped ring would require another
proof against delayed readers. Bound each series before recycling.

Never recycle a crashed writer's partial claim individually. It may
have changed data without recording progress. Revoke the whole generation,
discard unsealed results, reap every child by its original process handle,
check remaining owners, then remove the mapping. Retry interrupted
cleanup without reissuing the same generation. Quarantine unknown owners.
A timeout or a PID cannot authorize reuse. PostgreSQL shared memory
needs a separate lifetime and abnormal-exit review.

Use explicit barriers outside measurements to stop a writer before,
during and after ownership and copy, and a reader before, during and
after comparison. Also stop both, lose a coordinator, delay a live
writer, reopen an old mapping, replay stale identities and interrupt
cleanup. Reject incomplete or wrong replies and superseded publications.
Require zero false successes, unexplained results, double releases or
residual mappings after confirmed cleanup. Limit fault children to
30 seconds and cleanup after a confirmed stop to 5 seconds. Compare
deterministic ledgers across Windows and ARM64, excluding timing.

### Bounded measurement

Freeze implementation before fresh seeds 1001 through 1005. Preserve
the [schedule](scheduled-shadow.md#native-checks), 2,048 ranges per cell,
normal 50 us gap with 1/4/16 producers and two consumers. Require 15/15,
all offered bytes without skips, p99 issue lag <=1 ms, completion within
5 ms after final deadline. Warm both, run two identical threaded A/A
controls per depth, then five alternating pairs, reference first on odd
seeds. Use scheduled p99 and achieved pages/s with the [paired rules](README.md#comparison-protocol)
and inclusive quartiles. No winner on unmatched work, a missed gate,
absolute A/A drift over 5% or an interval overlapping +/-5%.

At seed 1001 sweep all depths, 1/2/4 lanes and 200/50/10/2 us gaps,
reusing the paired 50 us observation for two lanes. Add skew, burst,
slow, stalled and periodic service at 16 producers and 50 us. Keep
reduced timestamp controls separate. Require explicit reconciliation
of all rejections. Compare CPU roles and logical shared bytes once.
Report process-private memory separately. No absolute host comparison.
Limit mapping metadata to 1 MiB, total private commit plus one mapping
to 512 MiB, each short invocation to 60 seconds, each remote short
job to 20 minutes and journals to 256 MiB per host.

Only after normal qualification attempt 5, 15 and 60 minute stages in
order. Use the same normal rate and two consumers at depth 16, continuous
absolute deadlines across windows, a separate per-stage wall limit of
duration plus 120 seconds and 256 MiB reports. Each stage requires all
short-run invariants, the same p99 and drain bounds per window, no
unreconciled work, saturation or accumulating pending work. Report mean
and worst windows. Reject growth above 16 MiB private commit from
the first complete minute to the last. Keep per-window counts by reader
and width, latency histograms, first/last identities and independent
input and output digests. Never substitute a short run for endurance.

### Source lifetime

Use pinned PostgreSQL 19.0 in a private, disposable network-disabled
container, one 8 KiB synthetic heap and the reviewed stock build.
Bound each container to two CPUs, 512 MiB and 900 seconds. Test a
separate EXCLUSIVE holder and a transaction-owned final decision.
Attempt mutation with outstanding work at release, cancellation, rollback,
termination, hard exit, maintenance and address reuse. Include forced
hint activity, a commit, a savepoint, recovery and an autovacuum challenge.
Inspect files only after stop. A single unguarded write or unproven
release order blocks 7d.5. Require a separate ADR even on success.

### Integrated offline control

At the frozen short result `238eb55`, test whether a separate process can
validate the **eligible prefixes** from both 7d.4 mappings and reject a
changed reference. Revalidate complete inputs, then take the first 2,048
ordered widths of each of the 40 audited 7c.3 members. Those widths have
no per-page identities. Assign synthetic ones and never infer their
original arrival times. Use four producers, two consumers and a 200 us
gap, per-generation limits as above, one pass. Repeat on ARM64. Compare
logical outcomes, excluding clocks. Account for all rejected pages.
Use unique synthetic reference tags per range and verify every byte.
Challenge both reply orders, missing or duplicate events, stale owner,
changed completer, changed address, retry, checksum failure, crash and
invalidation before sealing. Neither prior study contains live page bytes.

### Follow-up controls

At `238eb55` all five 16-producer normal cells missed the 1 ms issue
gate, including offers late throughout the schedule. Test the hypothesis
that spinning for most of each producer's 800 us interval competes with
its peers. Outside the reservation window only, sleep once until 300 us
before the original deadline when possible. Keep absolute deadlines and
every other rule. At depth 16 only, warm both, run two identical spinning
A/A controls then five alternating pairs (spinning first on odd seeds
1006 to 1010). Evaluate issue p99, CPU by role and unchanged normal
bounds with the same noise and paired rules. This is diagnostic only.
It cannot replace the registered series or authorize endurance.

Repeat the lifetime probe with synthetic peers suspended at the first
copy and first comparison throughout source loss. Park the two trials
independently, cap the combined database control at 25 seconds, confirm
both are still pending after the holder has gone, retire both and reject
the delayed replies. Limit fault process lifetimes to 30 seconds. This
tests a conservative rejection path under known loss. It cannot prove
ordering between PostgreSQL and an external observer.
