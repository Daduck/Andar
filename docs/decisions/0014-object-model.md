# 0014 · Keep object access experimental

Status: accepted for the local lab.

## Context

The [5a control](../../experiments/pressure-results.md) left saturation
open. A remote client would add operational cost before we know which
patterns benefit. A deterministic model can isolate queueing and pricing
at matched offers without account access.

## Decision

Keep the Python model separate from the Rust reader. Charge every attempt
and received byte to the owning database. Keep report pages distinct
from lookup pages. Compare equal work against a point report and measure
interference against no report. Retain all seeds. Require service coverage
before interpreting a price reduction as a viable change.

The [5b study](../../experiments/object-results.md) found an aggregate
p99 tie that hid a 38.75% worst eligible database regression. Larger
transfers also increased sparse cost under the low GET price. Neither
always grouping reads nor adding a priority queue is justified as a
default. A workload-specific rule needs independent confirmation.

## Consequences

Proceed to isolated physical I/O checks in 5c. Keep 6a and 6b conditional.
A real client would need verified bytes, object generations, failure
isolation and measured costs. Model fault flags only test policy logic.
Longer windows for low-rate databases require new fixed offers and
budgets. Do not select only active databases after seeing their latency.

Keep the [PostgreSQL checks](0003-tiered-roadmap.md#postgresql-integration)
independent. PostgreSQL remains authoritative for every live page.
