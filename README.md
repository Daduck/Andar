# AndarDB

AndarDB is an experimental Rust storage engine for PostgreSQL 19. The first experiment asks whether a large sequential scan pushes frequently used pages out of a small cache.

| Component | Status |
|---|---|
| Trace simulator | Verified locally |
| Local file reader | Verified locally on Windows and Linux under WSL2. Immutable snapshots only |
| PostgreSQL 19 | Separate SQL control verified locally. Integration planned |
| Object storage | Planned |

On the [first small run](experiments/first-results.md), scan-resistant admission
requested **20.4% fewer file bytes** than LRU at depth one. At depth 16 under
WSL2 that advantage shrank to 4.5%. The experiment did not establish a
latency improvement or physical disk savings.

## Run the experiment

Use stable Rust (tested with 1.101.0), Git and Python 3.10+ for the host probe. No database or account is required.

```sh
cargo run --locked --release -p andar-bench -- demo --profile small --seed 42 --out runs/first
cargo run --locked --release -p andar-bench -- verify --run runs/first
cargo run --locked --release -p andar-bench -- compare --run runs/first --policies lru,clock,scan-resistant
```

Open `runs/first/report.html` locally. Pick a fresh output directory for each run. Try `--profile tiny` for a quick check. Compare A misses during the scan with the same interval in the alone control. All 32,768 scan requests must still complete in the small mixed workload.

## Read real pages

Allow 530 MiB free in addition to build space. The first command creates
a synthetic snapshot, checks every byte, and runs an uncached control,
LRU, CLOCK and scan-resistant admission at depths 1, 4 and 16.

```sh
cargo run --locked --release -p andar-bench -- file --profile small --seed 42 --out runs/pages
cargo run --locked --release -p andar-bench -- verify --run runs/pages
cargo run --locked --release -p andar-bench -- codec --run runs/pages
```

Read `runs/pages/summary.csv` for the file comparison. The optional codec
command prints two JSON lines. The [snapshot format](docs/decisions/0002-snapshot.md)
accepts arbitrary 8 KiB payloads through `andar_core::store::Layout::create`.
Use only synthetic data here. This prototype has no SQL adapter, live writes
or recovery protocol.

[Workloads](workloads/README.md) · [Protocol](experiments/README.md) · [SQL control](bench/postgres/README.md) · [Plan](PLAN.md) · [Backlog](BACKLOG.md) · [Dependencies](THIRD_PARTY.md) · [Apache-2.0](LICENSE)
