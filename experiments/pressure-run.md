# Operating the 5a pressure control

Use the [frozen protocol](pressure-study.md). The measured worker
revision is `27b01afd8619460603b075ed5f3d8e93515602fa`. The [smoke
test](../bench/postgres/README.md) remains available separately.

## Environment

Use a clean detached checkout on a dedicated host or in an approved
idle window. Run on AC power. Verify free host memory, VM memory and
disk space inside the VM and on the host. Require a local Docker Linux
engine with cgroup v2, four or more logical CPUs and at least 6 GiB VM
memory. Check support for container memory, swap and CPU limits before
running. The trial verifies their effective values. Use an existing local
Docker context with a named pipe or Unix socket. Never forward a socket,
share a user's private Docker configuration or attach a production data
directory. Use a fresh private root on each computer.

The official PostgreSQL 19.0 multi-platform image index matches the
original control. The Linux amd64 child digest is
`sha256:d455254c50c665d80688ad9e17f061fcb1ce9c317a213ef8a3816022f10efd81`
and Linux arm64 is
`sha256:d6722b8662a98955c4eb365a393854d23568af3b2fc2d7ebfbbaaceddb013f12`.
The engine, native host and selected image architecture must agree.
Check the recorded package build and settings for each machine.
The worker pulls no images. Prepare the local engine first.

```sh
docker info
docker pull postgres@sha256:a3b48114862b375a73475637947e96ac529f8833eb805f85e9b3c7257e5f03e8
python -m unittest lab.test_sql_trial lab.test_pressure
```

Check the [worker boundaries](../docs/decisions/0004-experiment-workers.md).
Use one process per physical machine including any guests. Run Windows
and WSL2 jobs serially. Supervise activity, free space and pressure.
Pause new admissions on user activity. Stop on unsafe pressure. The
container has no network and uses an anonymous volume. Host clocks do
not determine SQL timing. The server and clients share a single guest.

## Run

```sh
python -u -m lab.pressure run runs/pressure --limit 12
python -m lab.pressure status runs/pressure
python -u -m lab.pressure run runs/pressure
```

The optional limit counts total accepted members across restarts.
Omitting the limit runs the same preflight gates before admitting the
other panels. Each start binds a task and the preceding receipt digest.
Wait for 205 accepted members for a complete host. There is no cross-host
barrier. Replicate the fixed schedule locally rather than moving half of
a pair to another machine. The application worker slot does not exclude
unrelated processes. Verify actual availability before dispatch.

```sh
python -m lab.pressure rest runs/pressure
python -m lab.pressure wake runs/pressure
python -u -m lab.pressure run runs/pressure
```

Rest stops admission between trials. Wake only clears the pause flag.
Check the original foreground process before resuming. Preserve every
attempt. An excluded or interrupted trial stops automatic admission.
Review the cause, current resources and ledger before any explicit retry
of the same slot using `--retry INDEX`, where INDEX is the last zero-based
attempt number. A lost receipt consumes 180 s. Do not retry a valid
measurement or use a new root to recover the budget. The frozen worker
status command charges reservations as exclusions until they finish.
Use the analysis checkout below to distinguish pending work.

## Review and monitor

Use a current analysis checkout and supply actual journal paths relative
to it. Use private copies of only the reviewed trial records for remote
replay. Verify transfer checksums separately. Do not include an unrelated
worker tree. The first path is primary. Additional paths are independent
replication and architecture checks in that order. Paths for pending
workers can be supplied to serve before the journals exist.

```sh
python -m lab.pressure status runs/pressure
python -m lab.sql_monitor serve runs/pressure --port 8789
```

Open [the local monitor](http://127.0.0.1:8789/#workers). A completed
member is a recorded observation. A decision needs all five pairs and
their controls. No browser action launches or approves a trial.

After all workers stop, replay from the compressed originals. Include
only populated roots in the export. Repeat the export and compare bytes
using the same shell and encoding.

```sh
python -m lab.pressure verify runs/pressure
python -m lab.sql_monitor export runs/pressure > runs/review-one.json
python -m lab.sql_monitor export runs/pressure > runs/review-two.json
python -c "from pathlib import Path as P; assert P('runs/review-one.json').read_bytes() == P('runs/review-two.json').read_bytes()"
```

Check accepted counts, excluded attempts and the terminal chain digest
against the operator's capture. Verify physical separation independently.
Review the effect, recovery and resource tables using
`python -X utf8 -m lab.sql_report runs/review-one.json`. This formatter
requires completed hosts. It trusts the input export. Use the independent
replay first and review any output before sharing it.
A partial replay does not qualify as a completed study. Keep all raw logs,
receipts, identifiers and exports private.
