# Isolated PostgreSQL control

With Python 3.10+ and local Docker (Linux containers), run
`python bench/postgres/run.py runs/sql --seconds 5` from the checkout.
The pinned official image contains Debian PostgreSQL 19.0-2.pgdg13+1 on amd64
(upstream REL_19_0, 5c839a2a08b9b87a349be97371fac6c5a2873b10, PostgreSQL License).
The package build is identified by image digest and pg_config output. No server
code is distributed here. Start a new series on any image change.

The container has no network, published ports, host mounts or external database
credentials. It creates a fresh cluster, uses a local socket and removes its
anonymous volume on exit. All tools run inside it. Inspect trial.log for the
build, effective settings, deterministic answer, plans, counts, failure totals,
relation I/O deltas and cgroup snapshots where supported. Reject any failed
transactions. The scan must execute and touch shared buffers. It can fit in RAM.

Compare one and eight active clients, each group targeting 2,000 total requests/s,
first alone and then with a single unthrottled report client. Each trial has a
separate one-second warmup, scan and one-second pauses before and after timing.
pgbench schedules arrivals with seed 42. Processes start independently so
overlap is approximate. Deltas include monitoring and background work. This
short functional control cannot estimate an engine benefit or host disk reads.
