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

## Verification

Run the Rust checks above and the [demo and verification](README.md#run-the-experiment).
For the coordinator use a clean checkout, a locked release build and the
following checks. Use `python3` where needed.

```sh
cargo build --locked --release -p andar-bench
python -m unittest discover -s lab -t .
python -m lab.check
```

The last check uses a fresh temporary local journal. It kills its own test
worker, resumes with the server offline, restarts on the same loopback URL,
checks byte-identical exports, tests cancellation and exhausts trial and
storage limits. Avoid running it alongside timing studies.

For changes to the private pool, also run `python -m lab.pool_check --buffered`
with OpenSSL on PATH. It creates temporary credentials and starts private
loopback processes. This verifies recovery on one host. Use the [pilot](docs/private-pool.md)
for distinct hardware. Never attach a private worker to CI.

For E4, run `python -m lab.slot` to build under the shared Windows/WSL
worker lock. Use the [check preset](experiments/campaigns.md#scheduled-local-search)
and its offline reconciliation in a fresh root. Keep the same pinned
checkout and environment across restarts. Serialize even unrelated builds
and validation on this host. All timing and screening remains opt-in.

For E5 and 4d, use the [reuse check](experiments/campaigns.md#precision-and-reuse-search)
in a fresh root after the guarded build. Reconcile it offline. Longer studies
are opt-in. Preserve prior evidence and freeze the [protocol](experiments/reuse-study.md)
before measuring. Keep independent checks out of the optimizer.

For a physical replication change, also run `python -m lab.doctor` and
`python -m lab.replica_check` on a clean locked release. The latter uses
historical diagnostic inputs in a temporary directory. Keep the approved
[physical study](experiments/physical-run.md) separate from tests and CI.

For E6 follow the [sustained runbook](experiments/sustained-run.md).
The buffered pool check also verifies a v4 development-only diagnostic.
Use separate clean measurement trees. Keep the release and local
allowlists unchanged across restarts. Replay the private journal offline.

For E7 follow the [three-host runbook](experiments/scale-run.md).
Preserve the [audited run](experiments/scale-results.md). Keep completed
receipts, distinct inputs and post-cutoff drains separate. Verify the
study label and worker groups when testing multiple monitor instances.
Keep [4g](experiments/scale-language.md#4g) local and isolated. Do not mix
language experiments with worker scaling or change the measured checkout.
For Blood changes follow the [native checklist](experiments/blood/README.md).
Keep test sources separate from measured builds. Require serial parity
and observed-order replay before paired file measurements. Recompute
[all verdicts offline](experiments/blood/file-protocol.md#replay).

For 5a follow the [SQL procedure](experiments/pressure-run.md). Run
`python bench/postgres/run.py runs/sql-smoke --seconds 5` with a fresh
root on an isolated local Docker engine. Keep timing studies opt-in and
serial with builds and checks. Replay compressed logs independently,
compare exports and verify the SQL monitor using
`lab/pressure-browser.js` on its own port. Preserve excluded attempts.

For the optional browser check, serve a journal with at least one real
accepted job. From the repository root, using Playwright CLI 0.1.27 with
a local browser, run `playwright-cli open http://127.0.0.1:8765/` followed
by `playwright-cli run-code --filename lab/browser-check.js` and
`playwright-cli close`. Browser-only fixtures exercise both signs, changed
references, exclusions, stale data and recovery. No test route is served.

## Local-first CI policy

**Local-first CI is a project constraint, not a missing hosted check.**

- Run relevant tests, builds, browser checks and other development validation on approved local compute first. Use the owner's existing trusted local runners for compatible CI jobs; prefer isolated local Linux/Docker where explicitly provisioned. Do not assume Windows and Linux are interchangeable.
- Respect the owner's machine-wide capacity and household-activity admission rules. A runner that is online but intentionally on standby is not available. Wait for eligible capacity; do not interrupt active jobs, override standby labels, or silently fall back to paid hosted runners.
- Keep untrusted/fork/bot PRs off household runners; preserve private-repository and trusted owner/trigger checks, least privilege and production credential isolation. Keep approved hosted exceptions for platform-specific requirements, independent backups/health checks and protected release/migration gates until an equally safe alternative is verified. Required check identities and actual coverage must not be weakened.
- Before adding or expanding hosted jobs, triggers, frequency, matrices, retry loops or duplicate verification, justify the platform/availability need, estimate additional hosted job-minutes (including macOS SKUs), show a cheaper local or scoped alternative, and obtain owner approval. Prefer reusing proven results for the same code/relevant inputs, and avoid restarting expensive checks for metadata-only edits. Never replace a failed/required check with an unearned skipped success.
- Treat a household-aware wait differently from a broken runner. Report genuine failure or a necessary exception; do not launch duplicate jobs or change runner labels, budget, approvals, or release settings merely to clear queues. Use local checks for documentation-only changes and avoid unnecessary hosted dispatches.
