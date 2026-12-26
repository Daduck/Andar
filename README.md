# AndarDB

AndarDB is an experimental Rust storage engine for PostgreSQL 19. The first experiment asks whether a large sequential scan pushes frequently used pages out of a small cache.

| Component | Status |
|---|---|
| Trace simulator | Verified locally |
| Local file reader | Planned |
| PostgreSQL 19 | Separate SQL control verified locally. Integration planned |
| Object storage | Planned |

## Run the experiment

Use stable Rust (tested with 1.101.0), Git and Python 3.10+ for the host probe. No database or account is required.

```sh
cargo run --locked --release -p andar-bench -- demo --profile small --seed 42 --out runs/first
cargo run --locked --release -p andar-bench -- verify --run runs/first
cargo run --locked --release -p andar-bench -- compare --run runs/first --policies lru,clock,scan-resistant
```

Open `runs/first/report.html` locally. Pick a fresh output directory for each run. Try `--profile tiny` for a quick check. Compare A misses during the scan with the same interval in the alone control. All 32,768 scan requests must still complete in the small mixed workload. Simulated source reads do not measure disk or SQL performance.

[Workloads](workloads/README.md) · [Protocol](experiments/README.md) · [SQL control](bench/postgres/README.md) · [Plan](PLAN.md) · [Backlog](BACKLOG.md) · [Dependencies](THIRD_PARTY.md) · [Apache-2.0](LICENSE)
