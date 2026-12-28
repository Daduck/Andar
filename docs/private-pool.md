# Private worker pilot

For three physical groups see the [E7 operator guide](../experiments/scale-run.md).
The [E7 results](../experiments/scale-results.md) cover three verified
machines. A worker stops when its last eligible window drains. Its status
belongs to that journal, even if the machine remains available elsewhere.

For [5a](../experiments/pressure-run.md), run one isolated SQL schedule
on each eligible computer. Keep Docker access local. Copy only reviewed
journals over an approved private transport and verify checksums. The
pool does not lease SQL commands or carry container credentials.
The SQL monitor and the earlier journal dashboards have independent URLs.

Use [E1](../experiments/campaigns.md#run-locally) for one standalone
machine. The optional [pull service](decisions/0007-private-pull.md)
coordinates approved experiments across a trusted private network.
The operator chooses the machines, physical groups, hours, jobs and limits.
No agent installs itself, fetches code, changes firewall rules or starts
public infrastructure. This is a trusted lab. Do not expose it to the
internet or run generated or unreviewed code.

## Supported workers

The pool accepts Windows, Linux and macOS builds. Run the independent
resource check below before enrollment. Native macOS uses the process
high-water mark from getrusage plus current RSS from proc_pidinfo.
The worker stops if it cannot sample a running child. A Linux
guest on a separate computer can exercise transport when its build and
preflight pass. Record virtualization explicitly, keep the same resource
group as its physical host and avoid inferring native OS performance.
The pool runs approved campaign definitions. It does not split an active
local search or migrate its journal between computers.

## Before enrollment

Use the **same reviewed commit** on all hosts. Use a clean checkout, stable
Rust, Git, Python 3.10+ with SQLite and TLS, and the OpenSSL command line
on the coordinator. Work from the repository root. Substitute `python3`
on Linux or macOS. Keep clocks synchronized and exclude sleep during timing.
Use a private OS account and local disk. On Windows restrict the runs
directory to that account using its ACL. On Unix use a private directory
with mode 0700. Keep credentials, invitations and evidence outside shared
folders. Review the [resource model](#limits-and-failure-handling).

On each computer run the following once. The second command writes the
same five reviewable definitions locally. Use a fresh directory.

```sh
python -m lab.slot
python -m lab.doctor
python -m lab.pilot prepare runs/pilot
```

Record the commit, OS, compiler and physical separation privately. A VM
and its host must share the same group. Run one worker per machine.
Use a separate coordinator if possible. Finish all builds, definition
checks and other competing work before starting timed trials. Stop
independent E1 work on those physical groups.

## Coordinator

Replace 192.168.10.5 with a reachable private IPv4 address already assigned
to the coordinator. Omitting `--host` restricts the service to loopback.
Use an existing isolated network with access limited to the lab machines.

```sh
python -m lab.pool --root runs/pool init --host 192.168.10.5 --seconds 12000 --cpu-seconds 220000 --trials 1300 --disk-mib 16384
python -m lab.pool --root runs/pool invite north --group desk
python -m lab.pool --root runs/pool invite south --group bench
python -m lab.pool --root runs/pool queue runs/pilot/north-repeat.json --target north
python -m lab.pool --root runs/pool queue runs/pilot/south-shuffle.json --target south
python -m lab.pool --root runs/pool queue runs/pilot/north-mixed.json --target north
python -m lab.pool --root runs/pool queue runs/pilot/south-mixed.json --target south
python -m lab.pool --root runs/pool queue runs/pilot/failover.json
python -m lab.pool --root runs/pool pause failover
python -m lab.pool --root runs/pool serve
```

Queueing checks the immutable inputs, rebuilds a temporary snapshot for
buffered work and computes independent deterministic controls. Allow 600 MiB
extra free space for this preflight. Optional queue filters include
`--os linux` and `--arch x86_64`. A target pins a task to one alias.
Only untargeted tasks can move to another worker. A retry is a new
generation of that entire task. The default allows one retry.
Run the following separately on the coordinator.

```sh
python -m lab.pool --root runs/pool status
python -m lab --root runs/pool serve
```

The [monitor](http://127.0.0.1:8765/) stays local and read-only.
The worker service uses HTTPS on port 8766. The 90-day certificate pins
the server IP. Transfer just the intended invitation (`north.invite` or
`south.invite`) privately and with authenticated integrity to the matching
worker under `runs/`. Never transfer the server key. A stolen unused
invitation grants enrollment. Revoke a suspected alias immediately.

## Add a computer with two public fingerprints

Use a fresh alias, a distinct group for each physical computer and
the **same pinned release** as the coordinator. Keep the existing
group for another OS on the same host. Check the revision and the
resource probes above. Choose either this method or a file invitation
for each alias. Only the coordinator has to be reachable. Use a
trusted channel to compare the two public fingerprints. Never share
the contents of a worker file. All examples start in the checkout.

On a new worker generate the local secret once and copy the printed
request fingerprint to the operator.

```sh
python -m lab.pool --root runs/third request
```

With a running coordinator, replace REQUEST with that fingerprint.
Send the resulting public certificate fingerprint back to the worker.

```sh
python -m lab.pool --root runs/pool approve third --group studio --request REQUEST
```

On the worker replace PIN and the example private address. This
example admits only the local simulation definition. To schedule
work, the operator can queue that definition once with --target third.
Use a distinct campaign alias if its name already exists, changing
both reviewed copies before enrollment.

```sh
python -m lab.pool --root runs/third join third --host 192.168.10.5 --pin PIN --allow experiments/local.json
python -m lab.pool --root runs/third work
```

The public fingerprint is insufficient to enroll. The worker must
prove possession of the original secret over pinned, IP-verified TLS.
A wrong certificate stops the exchange before any secret is sent.
Retry an interrupted join with the original root and identical arguments.
After enrollment the one-time request is removed. Use the same work
command after stopping or rebooting. No Codex session is required.
For unattended use, review the limits and local schedule first.

## Workers using file invitations

After reviewing the definitions, enroll north once and start its loop.

```sh
python -m lab.pool --root runs/worker enroll runs/north.invite --allow runs/pilot/north-repeat.json runs/pilot/north-mixed.json runs/pilot/failover.json --lanes 17 --memory-mib 768 --disk-mib 6144 --hours 0 24
python -m lab.pool --root runs/worker work
```

On the other computer use its own invitation and definitions.

```sh
python -m lab.pool --root runs/worker enroll runs/south.invite --allow runs/pilot/south-shuffle.json runs/pilot/south-mixed.json runs/pilot/failover.json --lanes 17 --memory-mib 768 --disk-mib 6144 --hours 0 24
python -m lab.pool --root runs/worker work
```

Discard spent invitations privately. A failed enrollment can be retried
with the same arguments. Use `work --once` to drain pending receipts and
poll once. Otherwise the foreground worker retries disconnections and
polls for approved work. `--hours 22 6` permits new work fitting between
22:00 and 06:00 UTC. Use `rest` and `wake` in place of `work` in another
terminal to drain or resume local claims. Use Ctrl+C after draining.
On restart run the same `work` command with the original root. A second
worker process cannot own the same root.

For unattended startup use a Windows Task Scheduler task at logon or a
Linux user service or a macOS LaunchAgent with the repository as its working directory, the
absolute Python executable and the same `-m lab.pool --root runs/worker work`
arguments. Use the same restricted account, prevent concurrent instances
and keep the same Python environment, PATH and release build. Do not put
secrets in arguments. Revoke and re-enroll under a fresh alias and worker
root to change permissions. Retain the old roots for evidence. Rotate
expired certificates by creating a fresh pool and enrolling again after
draining the old one. A new pool needs an explicit new budget.

## Physical acceptance exercise

1. Observe separate repeat and shuffle jobs. Check both mixed jobs on
   their respective machines. Each contains calibration, A/A, comparisons
   and probe overhead. Keep all losses. Compare signed local changes only.
2. After those four campaigns finish, put south at rest. Resume failover
   with `python -m lab.pool --root runs/pool resume failover`. Once north
   claims this shifted-range study, stop the coordinator service during the trial. Keep the
   website up. Verify that north retains its outbox. Take north offline
   by stopping its worker after the outbox exists.
3. After the 30-second lease expires, restart the same coordinator
   `serve` command. Wake south. Verify that it accepts generation two.
   Restart north to deliver the late receipt. The original remains
   excluded. Verify that the independent E1 CLI still runs offline.
4. Run `python -m lab.pilot audit runs/pool`. It checks aliases,
   complete definitions, consistent worker assignments, distinct host
   profiles and groups, expiry and a late submission after acceptance.
   A worker-loss notice alone fails the check. Compare the late digest
   in the private ledger with the original outbox when reviewing delivery.
   The printed columns are campaign, depth, policy, control,
   signed changes in bytes, A p99 and A throughput, then verdict.
   On the operator's computer, add
   `--outbox runs/worker/job-failover-1/outbox.json` to audit to
   verify the digest and replay the original in an isolated journal.
   Record physical separation manually. A group label cannot prove it.

The automated `python -m lab.pool_check --buffered` exercise uses process
loss, HTTPS and simulated groups on loopback. Keep that evidence separate
from the physical checklist. Do not run checks during timing studies.

## Limits and failure handling

- Budget units are elapsed benchmark seconds, reserved lane seconds,
  attempts and retained artifact MiB. The coordinator reserves each full
  campaign before dispatch. Complete receipts reconcile time, lanes and
  trials. Disk remains charged at the reservation. Failed, cancelled and
  lost leases consume their full reservation. An expired group stays
  fenced until its original cutoff plus setup allowance. A different
  group may take over. Preflight, compilation, journals and transport
  are separate operator costs. Keep headroom for them.
- Worker limits are per campaign with one concurrent lease. Available
  disk also accounts for retained work. Defaults are 3,600 seconds,
  36,000 lane seconds, 500 attempts, 4,096 MiB disk, 512 MiB benchmark
  RSS and two lanes. Buffered preparation needs 17 lanes. A lane is a
  charged benchmark thread or helper. RSS and disk are sampled limits.
  They do not provide OS isolation. The monotonic local deadline remains
  active without a connection.
- A pool admits at most 200 jobs and 250 local attempts per definition.
  The result envelope is limited to 8 MiB. It carries member counters
  and request bindings. Traces and raw files remain on the worker.
  Delivery is retried from disk. A stopped service can restart on its
  original root. Back up stopped roots privately, including credentials.
- `status` shows worker activity, lease generations, expiry and remaining
  budgets. For `incompatible`, check approved definition, OS, architecture,
  target, limits and build. For `local-limit`, check disk and UTC hours.
  For `fenced`, wait for the lost attempt's cutoff. For TLS errors check
  the address, time and invitation. Never disable verification.
- Use `pause NAME` and `resume NAME` for pending tasks, `cancel NAME`
  for a pending or active task and `revoke ALIAS` for a worker on the
  coordinator. Cancellation reaches a connected worker on its next
  heartbeat. Disconnected work can continue until its local deadline.
  Late, invalid and conflicting receipts cannot score. The operator
  controls retries. No result authorizes deployment or promotion.

## Local verification record

Windows and Ubuntu under WSL2 each ran the loopback check with the
optional buffered job. Two real worker processes used simulated groups.
The rehearsal covered concurrent independent campaigns, a repeated
candidate, a killed worker, coordinator restart, a disconnected outbox,
expiry, reassignment, a late original, identical redelivery, conflicting
redelivery and revocation. A second loss scenario lets the original
worker finish offline, accepts a full retry and delivers the original
receipt last. Its digest must match the outbox and the accepted campaign
must remain byte-for-byte unchanged. The regenerated export was byte-identical.
The monitor identifies loopback groups and the physical audit rejects
them.

A separate cross-OS check at revision `9692dd4` used an Ubuntu coordinator
and a Windows worker over loopback. All eight simulation seeds were
accepted. A Windows worker and a Linux worker then ran the same tiny
repeat definition at depth 1 under separate aliases in one physical group.
Both sets of 33 pairs were accepted. This checked portable inputs, local
executable binding and independent receipts. These runs are transport
checks only. A later [two-computer pilot](../experiments/physical-pilot.md)
passed the physical acceptance exercise. See the [4e runbook](../experiments/physical-run.md)
for replication of a frozen candidate. The [E6 runbook](../experiments/sustained-run.md)
combines pinned replication, rolling probes and a separate throughput control.
The separate [ARM64 replay](../experiments/reuse-screening.md#independent-arm64-replay)
verified synthetic results with operator assistance. It used no private
worker, coordinator, timed comparison or lease.
