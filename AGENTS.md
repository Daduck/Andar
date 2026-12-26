# Contributing to AndarDB

Use English and synthetic fixtures. Keep local measurements under runs/ and
private material outside the checkout. Use only a disposable, isolated
PostgreSQL control. Never target an existing installation or ingest an active
data directory.

Keep changes small. Review staged paths and content. Run cargo fmt --check, cargo clippy --locked --workspace --all-targets -- -D warnings, cargo test --locked --workspace and the documented demo. Preserve Cargo.lock. Record dependency source, version and license.

State the hypothesis, reference, workload and budget before measuring.
Apply the [comparison protocol](experiments/README.md#comparison-protocol).
Keep negative and inconclusive results. Separate simulation, file, device,
remote and SQL evidence. Never compare raw timings across machines.

Keep the [plan](PLAN.md) focused on outcomes, the [backlog](BACKLOG.md) on
tasks and decisions on constraints and alternatives. Label proposals and
experiments clearly. Link evidence when a decision changes. Only document
implemented commands as runnable.

For continuous experiments, follow the [worker boundaries](docs/decisions/0004-experiment-workers.md)
and [website export rules](docs/progress-website.md#publication-boundary).
Keep private workers independent of public CI. A score cannot authorize
execution, promotion, deployment or publication.
