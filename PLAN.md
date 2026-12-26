# Storage lab implementation plan

Start at 071443f. Keep each milestone runnable and review the evidence before advancing.

1. **Lab** — isolate generated data, record the environment and lock the build. Run a fresh PostgreSQL 19 cluster with deterministic SQL checks, query plans, and paired lookup/scan trials. Require the exact server major, 8 KiB pages and matching clients. A missing reference remains an explicit open check independent of Rust development.
2. **Simulation** — freeze the binary trace and oracle, then implement bounded LRU, CLOCK and a sequential bypass experiment. Compare the same active sequence alone, mixed and shifted. Include uniform and scan controls. Gate on golden cases, complete counts, repeatable replay, rejection of corrupt artifacts, an offline report and clean-checkout CI commands.
3. **Local engine** — after the simulator gate, write immutable synthetic pages. Validate every byte, corruption handling and restart before timing positioned reads. Compare uncached and three cached paths, then test concurrent readers at depths 1, 4 and 16 including failed shared reads. Account for memory, CPU and latency. Test compression separately. Require evidence before adding another layer.
4. **Later** — reproduce on independent hardware and inspect real storage traffic before proposing a PostgreSQL adapter. Keep remote storage, policy search and writes out of this iteration.

The first three milestones have local evidence in [first results](experiments/first-results.md).
Physical I/O, independent hardware and the latency guardrails remain open.
See [decisions](docs/decisions/0001-lab.md) and [backlog](BACKLOG.md).
