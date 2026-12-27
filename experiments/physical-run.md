# Operating the two-computer experiment

Use [the frozen design](physical-study.md) and [the E3 pilot](../docs/private-pool.md).
The dedicated coordinator has a different root, enrollment and budget
from the pilot. Keep the same pinned revision throughout each exercise.
The examples use a private address. Replace it with the address on the
operator's network. Use python3 on macOS and Linux. Run from a clean
checkout on both computers. Never run independent checks while timing.

## Before dispatch

Read the definitions in [replica.py](../lab/replica.py) and the schedule
in [physical.py](../lab/physical.py). The review covers exactly 25
campaigns per host. Ten simulation batches test capacity. Twelve buffered
campaigns test the primary hypotheses. Three independent confirmations
follow them. A campaign, including preparation, belongs to one worker.
The coordinator replays the synthetic answers and reconstructs each
scheduled pair. Code, pages and arbitrary commands cannot travel in a job.

On each computer run the following in sequence after the project checks.
Use a fresh directory for each screen. Compare the second digest between
hosts. It includes capacities and all outcomes and removes only
cache_bytes and metadata_and_flights_bytes. Independently inspect the
actual costs before proceeding. No file trial starts during this check.

```sh
python -m lab.slot
python -m lab.doctor
python -m lab.physical screen runs/screen
python -m lab.pool --root runs/replica-worker request
```

On the operator computer create the pool. The wall, lane, attempt and
artifact allowances apply to both groups combined. A fixed target per
campaign and zero automatic lease retries bound the total per group.
The worker permits 11,776 MiB of retained data. Allow additional room
for compilation and temporary snapshots. Check the original pilot ledger
and free space first. Stop if previous use leaves insufficient headroom.

```sh
python -m lab.pool --root runs/replication init --host 192.168.10.5 --seconds 120000 --cpu-seconds 2040000 --trials 3000 --disk-mib 23552
python -m lab.physical prepare runs/replication
python -m lab.pool --root runs/replication approve north --group desk --request FIRST
python -m lab.pool --root runs/replication approve south --group bench --request SECOND
python -m lab.pool --root runs/replication serve
```

Use the two public request fingerprints in place of FIRST and SECOND.
Verify the same public server fingerprint is returned for both.
Preparation is atomic. If interrupted before the transaction commits,
repeat prepare on the empty queue. When it commits, every task is held.
Do not rerun preparation on an existing queue.

## Start and stop

On each worker run the following, changing north to south on the second
machine and replacing PIN with the operator's certificate fingerprint.
Each worker builds its own exact allowlist from the pinned source.
The first command is only for enrollment. The second runs the worker
in the foreground until all 25 receipts have been acknowledged.

```sh
python -m lab.physical join runs/replica-worker --alias north --host 192.168.10.5 --pin PIN
python -m lab.physical work runs/replica-worker
```

After both enroll, start the monitor and the dispatcher on the operator
computer in separate terminals. No running Codex session is required.
The website at [localhost](http://127.0.0.1:8765/) cannot change the queue.

```sh
python -m lab --root runs/replication serve
python -m lab.physical drive runs/replication
```

The dispatcher releases the next block only after the previous block is
accepted. A paused task remains paused. To stop gracefully on a worker,
run `python -m lab.pool --root runs/replica-worker rest` and wait for any
active delivery. Stop that foreground process with Ctrl+C. To continue,
run wake in place of rest and restart work with the same root. Use the
original serve and drive commands after a coordinator restart. Never
delete leases, skip a failed stage, change the checkout or refill a
budget to get past a stop. A lost lease ends this fixed experiment.
The [pilot exercise](../docs/private-pool.md#physical-acceptance-exercise)
separately verifies reassignment and late delivery.

## Reconcile

Use `python -m lab.physical inspect runs/replication` for a partial
review during a run. It replays a private SQLite backup and reports
outstanding tasks. It cannot certify completion. After both workers
finish, stop the dispatcher and services. Reconstruct
the accepted receipts and verify the whole schedule offline. The audit
checks physical group and host identity separation, receipt digests,
complete replay, stage ordering, actual overlap and repeatable projection.
Confirm physical separation independently. Queue throughput uses the
coordinator clock. Pair timestamps use each worker's clock. A clock jump
can invalidate a throughput block.

```sh
python -m lab.physical audit runs/replication
python -m lab --root runs/replication export
```

## Interrupted confirmation

See the [registered addendum](physical-study.md#addendum-after-the-arm64-confirmation-lease-expired).
An expired task can never pass the original full audit. Use inspect
to reconcile the surviving receipts. Wait for the worker to return
and its original group fence to expire. Deliver any old outbox while at
rest. Resume only previously unclaimed, approved tasks under the same
worker with individual pool resume and work --once commands. Keep
the original failed delivery visible.

After sleep, check the last acknowledged delivery on the worker and
the latest lease state on the coordinator before starting a process.
An earlier idle or incompatible message can predate a lost lease.
Confirm the operator can keep the worker awake through delivery.
If the worker already has a late acknowledgement, leave it in place.

For this schedule the two remaining south tasks are repeat and A alone.
Check that both are paused and have no prior lease. On the operator
computer restart the original pool service on its original address if
necessary. Keep the dispatcher stopped. Release just the first task.

```sh
python -m lab.pool --root runs/replication status
python -m lab.pool --root runs/replication resume panel-1-1-1
```

With the old worker process stopped and its late delivery acknowledged,
use the existing worker root on the original release. The fixed
`lab.physical work` loop rejects an uncounted acknowledgement. Use one
ordinary pull at a time for the approved continuation.

```sh
python -m lab.pool --root runs/replica-worker wake
python -m lab.pool --root runs/replica-worker work --once
python -m lab.pool --root runs/replica-worker rest
```

Verify acceptance of 46 pairs in the coordinator before resuming
`panel-1-2-1` and repeating the three worker commands for 26 pairs.
Stop on any further loss. Inspect the original journal again. The
excluded mixed task stays expired.

For the separate mixed supplement run
`python -m lab.physical supplement runs/extra` on both hosts at the
new pinned revision. Use a fresh private pool with 5,400 seconds,
91,800 lane seconds, 140 attempts and 1,280 MiB total. Queue
`runs/extra/extra-0.json` for north and `runs/extra/extra-1.json` for
south, each with --retries 0. Use the ordinary pool fingerprint
enrollment with only the matching definition on each worker. Allow
17 lanes, 2,048 MiB RSS, 2,700 seconds, 45,900 lane seconds, 70
attempts and 640 MiB each. Run work --once. Audit this root separately.
Never combine its numerator or its noise bands with the first study.

Keep raw results local. The control bands for the common and local mixed
panels are separate, including when both use four epochs. A second control
at each transition uses the other member of the LRU/CLOCK calibration.
The Q2 comparison on repeat has its own A/A pairs. The monitor separates
resolved mixed improvements below target from unresolved data. No result
can select a default, publish data or schedule a new study.
