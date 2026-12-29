# 0004 · Continuous experiments on one or more computers

**Status** · E1 and E2 run locally under the [local journal decision](0005-local-journal.md).
[Private transport and enrollment](0007-private-pull.md) are available for
the E3 pilot. [Local search](0008-local-search.md) runs on one physical host.
[Physical replication](../../experiments/physical-pilot.md) passed for
the pilot. Public hosting remains open.

## Decision

Use the same [campaign contract](../../experiments/campaigns.md) on one or
many computers. A campaign groups related hypotheses, immutable inputs,
resource limits and a stopping rule. One coordinator owns the queue and
durable history. Workers request individual jobs. A trusted evaluator checks
evidence. The [website](../progress-website.md) reads a restricted projection
of that history. It cannot dispatch jobs or change baselines.

```text
approved campaign -> coordinator <-> workers -> isolated trials
                         ^                           |
                         +----- trusted evaluator <--+
                         |
                    durable history -> filtered snapshot -> website
```

On one machine, run these roles locally with a single writer and no external
service. A simple local persistent store is sufficient. Keep the CLI usable
independently. When another machine joins, retain one coordinator and the
same result format. Avoid a shared writable directory across machines.
The coordinator can be temporarily unavailable. Workers retain completed
outputs locally and retry delivery after reconnecting.

## Scheduling and recovery

- Enroll each worker explicitly in a private environment. Advertise capability
  classes such as OS, architecture, RAM, disk and supported tests. Assign
  compatible jobs only. Keep hostnames, credentials and paths private.
- A worker claims a time-limited lease on a job. Record a unique attempt and
  lease version. Renew by heartbeat. A lost lease permits reassignment within
  the retry budget. Preserve expired and late attempts as separate events.
- Atomically accept a result only for the current lease and unfinished job.
  Repeated delivery of the same outcome is idempotent. Reject conflicting
  submissions. A late result cannot replace the accepted one. An intentional
  repeat has a distinct job ID. Work can execute twice, scoring cannot.
- Persist queue transitions, deadlines and consumed resources before
  acknowledging them. Reserve budget before dispatch so two workers cannot
  both spend the final allowance. Reconcile actual usage, including retries.
  Treat an unaccounted attempt conservatively until resolved.
- Pause stops new claims. Let active jobs finish or cancel explicitly.
  Enforce local deadlines even when disconnected. On restart, recover the
  queue from durable state and account for expired leases before resuming.
- Serialize timed trials within a physical resource group. Keep competing
  builds and search processes off the measurement host. A VM and its host
  can contend for the same resources. Use separate hosts for parallel timing.

## Trust and rollback

Workers accept only approved campaign definitions and pinned revisions.
Public CI runs synthetic checks on hosted runners. No public workflow,
issue, comment or pull request can dispatch private work. Do not attach
private machines as self-hosted runners to a public repository.

Start with reviewed implementations and bounded parameters. Before running
generated code, isolate the build and execution in disposable environments
with enforced resource limits, no network, credentials or access to the
host checkout. Keep reference code, expected results, reserved inputs and
history outside candidate control. Pass requests through a narrow interface.
An independent evaluator must verify outputs and resource use. If isolation
is unavailable, skip generated code and continue the reviewed search.

Stop a campaign without affecting the storage engine. Keep the last reviewed
baseline available. New results can nominate a candidate for review. They
cannot merge code, deploy changes or replace the baseline automatically.

The [private dashboard](0017-private-dashboard.md) can retain reviewed
results independently. The controller remains the only source of new
machine observations. Cloud availability has no role in job admission.

## Why this scope

A manual collection of run folders cannot reliably recover interrupted work
or distinguish retries from independent evidence. A distributed scheduler
and hosted database would impose operational costs before the first local
experiment works. Revisit the single coordinator if measured queue delay,
availability or history volume becomes a bottleneck.
