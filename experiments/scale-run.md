# E7 operator guide

The [completed study](scale-results.md) used the procedure below.
Keep its journal intact. For another authorized run use fresh roots,
a new resource budget and new worker approvals. Check the study name
in the monitor tab. Older journals can be open at the same time.

The [recovery pilot](scale-pilot.md) pins the worker revision. Use
20dd1117f0ca44d82e6306ee809f4a05683734b7 for that campaign, including
late enrollments. Use a separate current checkout for analysis.

Read the [frozen protocol](scale-language.md), [private pool boundaries](../docs/private-pool.md)
and [verification checklist](../AGENTS.md). Use one clean detached checkout
per host at the same reviewed revision. Run all checks before the window.
Keep development in another tree. Never transfer private roots. The assistant
can exit once foreground processes are running under a persistent operator
session. No language model participates in claiming or scoring work.

Enroll under the account that will actually supervise the worker. On a
laptop keep power connected and prevent sleep during the wait for work
as well as during the run. Confirm a recent poll from every worker
before dispatch. Enrollment alone does not establish availability.

## Prepare

Use a fresh private directory on each host. Check that the operator
controls three different physical machines and that each permits this
work. Record platform, resources, version and private build identity.
Substitute an approved private IPv4 address for HOST and replace the
uppercase arguments below. Use python3 where required.

On each host run the locked release build with `python -m lab.slot`.
On the coordinator run the following command. Preparing oracles takes
time. Repeat the command with the same arguments after interruption
before any work starts.

```sh
python -m lab.scale prepare runs/coord --host HOST
```

On each worker run the first command once, substituting a distinct local
directory for WORK. Give only the printed fingerprint to the coordinator.
Approve it there with the second command. Use north, south and west for
ALIAS and a distinct physical GROUP for each. Start the server once.

```sh
python -m lab.pool --root WORK request
python -m lab.pool --root runs/coord approve ALIAS --group GROUP --request FINGERPRINT
python -u -m lab.pool --root runs/coord serve
```

On each worker authenticate with the public PIN returned by approval.
This writes and validates the local allowlist before enrollment. Default
port 8769 is private TLS. Keep the loopback website separate.

```sh
python -m lab.scale join WORK --alias ALIAS --host HOST --pin PIN
```

## Recover and measure

Run `python -m lab.scale rehearse WORK` once on north. Confirm that
`WORK/job-scale-recovery-1/outbox.json` exists. Stop the foreground
private pool server and restart it with the same command, directory and
pin. Start west first with the command below. Wait for
`scale-recovery 2 accepted` before starting north. North must report
`scale-recovery 1 late`. Start south as well.

```sh
python -u -m lab.scale work WORK
```

Keep all three processes running. On the coordinator, with WORK pointing
to the local north root, run the driver. Inspect status separately.

```sh
python -u -m lab.scale drive runs/coord --original WORK/job-scale-recovery-1/outbox.json
python -m lab.pool --root runs/coord status
```

The driver verifies the late receipt in isolation. Short controls use
fixed targets. Each long window maintains one queued spare per eligible
worker. Pulling on completion gives faster workers more work without
predicting duration. The next window waits for outstanding work to finish.
West exits after triple, south after dual. The coordinator records exchange
handling time inside the transaction, excluding transport and commit.
A missed response can be retried from the immutable outbox. Never delete
an unacknowledged job or reset a budget. Use pool rest and wake on a worker
to stop or resume new claims. Restart foreground processes on the same
revision with the same roots. Interrupting the driver does not suspend
leases or extend the cutoff. Check contact gaps and eligibility offline.
Keep incomplete runs. No worker may restart an invalid study automatically.

## Review

After drain, use the review checkout containing the audit tool. Keep the
original worker roots for independent regeneration. Use the same coordinator
and north paths as above.

```sh
python -m lab.scale_audit runs/coord --original WORK/job-scale-recovery-1/outbox.json
python -m lab --root runs/coord export
```

The audit reconstructs accepted proofs, checks the original late result
separately, verifies contact and overlap requirements and reports throughput
both through cutoff and over the common completed input prefix. Confirm
physical separation independently. Compare consecutive offline exports
after all processes stop updating the journal.

### Reading the audit

Use per_hour to compare the same stream within each arm. The new_inputs
and new_per_hour fields count first coverage across arms in execution
order. A receipt that drained in a previous arm cannot become a discovery
again. Compare common_seconds over the same completed prefix. A fast
receipt beyond a slower unfinished one counts toward throughput only.

Worker occupancy includes dispatch and verification during open leases.
The through_cutoff and with_drain sections count complete receipts.
Measured CPU sums both members' timed CPU seconds. Lane seconds are the
conservative budget charge. Control time includes reference selection
and A/A pairs. Peak RSS is the largest observed benchmark process peak.
Retained trial bytes exclude regenerated snapshots, receipt envelopes
and the coordinator journal. Check actual disk use separately. Overhead
includes recorded exchanges up to final drain, grouped by operation.

For each long window, record time to the first resolved improvement,
the longest gap between records including both endpoints and the final
gap. Count a receipt once per metric if any candidate raises the previous
best positive resolved median within a worker, workload, purpose, panel,
depth and reference. Track file bytes, lookup p99 and throughput separately.
Without a gain the first time is null and both gaps span the entire
window. These are exploratory observations. No metric authorizes promotion.
