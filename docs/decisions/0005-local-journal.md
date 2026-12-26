# 0005 · One local writer and a disposable progress view

**Accepted for E1, E2 and 4a.** This implements the local part of
[0004](0004-experiment-workers.md). The [first campaign](../../experiments/order-results.md)
survived interruption and demonstrated a loss as well as a gain. No storage
policy, snapshot format or PostgreSQL setting changes.

## Decision

Use Python's standard SQLite module for a private versioned event journal.
A dedicated local SQLite lock serializes workers within a lab root.
A write transaction records the approved campaign, workload identities,
limits and evaluator. Another reserves a job and unique attempt before
dispatch. Only the current unfinished attempt can contribute scores.
A unique index limits acceptance to one result per job. A repeat submission
must agree with the first. Recovery charges the whole outstanding reservation,
marks the lost attempt and creates a fresh attempt within budget. A timed job
contains both members. Retries repeat the pair. A deterministic job contains
all three policies and supplies two comparisons per case.

Pin a clean release build, dependency lock, compiler, host profile and
evaluator identity. Hash the exact generator bytes before dispatch. Compare
the executable digest before launching each process. The simulation verifier
regenerates all artifacts and supplies the checked counts in memory. A file
study validates the synthetic source and complete answers before timing.
Subsequent pairs check the source digest and use fresh readers. The worker
validates each child's measurements, accounting, execution identity and
units before recording either result. Coalesced reads are counted once.
The child watches its parent's pipe. Control commands remain local.

Keep the browser separate. Reconstruct the view in journal sequence using
only approved fields. Serve the last complete projection during export
failures. An explicit local review can link completed campaigns with disjoint
seeds. The original measurements remain separate. Only reviewed improvements
that repeated can appear as confirmed. No result can change a default.

## Alternatives and costs

A directory of mutable summaries lost the distinction between an interrupted
trial and a valid retry. A network queue and public site would add deployment
and access requirements before a second computer is available. The local
journal instead needs a trusted root on local storage and an unchanged build
during a campaign. A full rebuild on each refresh favors small histories.
Measure refresh cost before introducing incremental projections.

The trusted worker and evaluator share an OS account. A digest can detect
a mismatched artifact. It cannot authenticate measurements against a party
that can rewrite the journal or replace the evaluator. Host limits are
sampled or conservatively reserved. Do not run arbitrary binaries or scripts.
Keep competing builds off a timed host, including other lab roots and VMs.

## Rollback

Cancel or pause the campaign, stop the website and retain its private root.
Keep the originating checkout and binary to reproduce the measurements.
The standalone CLI and immutable storage format remain usable independently.
Start a fresh root for an incompatible journal version. [Private leases](0007-private-pull.md)
extend this journal in a dedicated pool root. Untrusted candidates,
publication and promotion require separate decisions.
