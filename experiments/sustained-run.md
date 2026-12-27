# Sustained two-host runbook

Read the [frozen protocol](protection-study.md) and
[private pool instructions](../docs/private-pool.md). Only use two
trusted, physically distinct hosts on a private IPv4 network. Substitute
the coordinator's actual address for the example below. Run the
coordinator and north worker on Windows, south on native ARM64 macOS.
Keep both connected to power and awake for the blocks, six hours of
work and any drain. Reserve one slot per physical computer. Leave WSL
idle. Avoid other builds, tests, monitoring benchmarks and system changes.

## Prepare

Use a clean detached checkout of
`ba0557217f7e7a93f3c04080877a18911fdc98e3` on both hosts for the
registered series. Keep the monitor and audit tools in a separate
current checkout. Check at least 16 GiB free before starting. Use
Python 3, OpenSSL and Rust stable. Follow [verification](../AGENTS.md#verification)
on each measurement checkout before running a worker. Use
`python3` where necessary. Record each build and doctor result. A new
study needs new inputs and a new registration.

The original screen ran with `python -m lab.protection runs/grid-4f`.
For the separate complementary simulation, run the reviewed
`experiments/partition.py` from revision `95a5a15` or later with the
measurement tree as the working directory. Supply the side and a fresh
output directory, for example
`python ../analysis/experiments/partition.py north runs/slice`.
Use south on the second host. Compare logical control digests.
This extra slice cannot change the representatives.

Run once on Windows. The prepare step computes the input hashes,
snapshot digests and serial oracles before any lease. It can resume
an incomplete preparation before the first grant.

```sh
python -m lab.sustained prepare runs/coord --host 192.168.1.10
python -m lab.pool --root runs/coord serve
```

In separate terminals run `python -m lab.pool --root runs/north request`
on Windows and `python3 -m lab.pool --root runs/south request` on macOS.
Send only the public request digests to the operator. Run each request
once. Substitute the corresponding digest in each approval.

```sh
python -m lab.pool --root runs/coord approve north --group desk --request NORTH_DIGEST
python -m lab.pool --root runs/coord approve south --group mac --request SOUTH_DIGEST
```

Return the printed public server fingerprint privately to each operator.
Use the same address and the default port 8768. The only approved jobs are
the local definitions for that worker. On Windows run

```sh
python -m lab.sustained join runs/north --alias north --host 192.168.1.10 --pin SERVER_DIGEST
python -u -m lab.sustained work runs/north
```

On macOS run

```sh
python3 -m lab.sustained join runs/south --alias south --host 192.168.1.10 --pin SERVER_DIGEST
caffeinate -is python3 -u -m lab.sustained work runs/south
```

## Observe and recover

Once both workers poll, use a separate coordinator terminal for
`python -u -m lab.sustained drive runs/coord`. Leave all four foreground
processes running independently of the coding sessions. A worker awaiting
the other side can report `incompatible`. Do not manually release held
work. The driver advances from accepted receipts only. The first twenty
assignments measure matched throughput. Each of the next thirty is pinned
to a specific worker. Up to 96 probes compete for free slots. The driver
stops offering probes after six hours and drains outstanding work.

Use the current analysis checkout for
`python -m lab --root PATH_TO_COORD serve` on the same PC. See the
[monitor](../docs/progress-website.md). Keep this page on loopback.
Use `python -m lab.pool --root runs/north rest` between claims to pause
north and replace `rest` with `wake` to resume. Use the same procedure
on south. Paused contacts cannot bridge an availability gap.
Restart the same service, work or drive command on the same pinned
tree and roots. Preserve the worker outbox and coordinator database.
Do not reissue requests, enroll again or reset a budget. A finished
receipt can be resent. An interrupted unfinished lease consumes its
reservation and cannot be scored. A lost task stops the qualifying
study. Retain the failure and register any follow-up separately.
Use the [ordinary pool](../docs/private-pool.md#add-a-computer-with-two-public-fingerprints)
for additional machines outside this locked two-host design.

After the drain wait for both workers to report stop and stop the private
listener. From the analysis checkout run

```sh
python -m lab.endurance_audit PATH_TO_COORD
python -m lab --root PATH_TO_COORD export
```

The audit reconstructs pairs from the private receipts and frozen
oracles, checks overlap, release order, contacts and budgets and reports
paired rate changes with inclusive quartiles. It rejects a joint idle
gap longer than the 120-second lease interval. Operator confirmation
of physical separation is still required. Never extrapolate six-hour
speedup from short matched blocks. Keep receipts, journal, keys, raw
outputs and progress JSON private. Only aggregate findings belong in Git.

## Rebuild the file oracles

After stopping workers, run this Python snippet in the clean pinned
coordinator checkout. It reconstructs the inputs, snapshots and serial
predictions from the frozen release. The study deliberately shares the
same job sequence for a matched pair of modes or two independent hosts.
Changing only the campaign metadata must reproduce the full specification.
This check is specific to the completed series. It cannot reproduce
a particular concurrent timing.

```python
import json
from contextlib import closing
import sqlite3

from lab import evidence, receipt, slot

with closing(sqlite3.connect("file:runs/coord/history.sqlite?mode=ro", uri=True)) as db:
    tasks = [json.loads(row[0]) for row in db.execute(
        "SELECT spec FROM tasks WHERE state='accepted' ORDER BY rowid")]

with slot.exclusive():
    seen = {}
    for task in tasks:
        cfg = task["config"]
        key = cfg["workload"], cfg["seeds"][0]
        if key not in seen:
            seen[key] = receipt.prepare(cfg)
        evidence.require(dict(seen[key], config=cfg) == task, "replay")
    evidence.require(len(tasks) == 100 and len(seen) == 75, "coverage")
```
