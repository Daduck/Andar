# 0012 · Separate worker scaling from engine substitution

**Accepted for an experiment.** Baseline 04b2ef6. The [E6 study](../../experiments/sustained-results.md)
found an aggregate short-block throughput gain of 78.07% with no lost campaigns.
The [new protocol](../../experiments/scale-language.md) separates capacity,
implementation cost and cache behavior.

Retain a single private coordinator and the authenticated pull protocol.
Use the same locked Rust release in each scaling arm. Select eligible
physical groups explicitly. Keep the two-host E6 schedule and its replay
intact. Fast workers may claim more disjoint work. Use actual completions
to assess whether duration prediction justifies more scheduling machinery.
Operator software (Codex, Gemini or a shell) confers no scoring authority.
The operator reviews a local checkout before enrollment. An accepted
receipt cannot select executable code, publish data or promote a policy.

Use isolated executables and identical, checked input for 4g. An in-process
foreign interface would confound ownership, layout, copying and failure
isolation. Keep Python orchestration, Rust data generation and the reference
engine. Blood cannot handle credentials or coordinator traffic. Its [publisher](https://github.com/anomalyco/blood/tree/v0.0.25)
describes the language as pre-alpha with known ownership gaps. Windows
support is experimental. Keep incompatibility evidence and a clean Rust
fallback even after a positive comparison.

The previous decision to test stock PostgreSQL remains the next database
question. Allow one bounded language study before that control. Do not
expand admission search, switch engines or deploy a service.

## Evidence and disposition

The [recovery rehearsal](../../experiments/scale-pilot.md) passed across
physical Windows groups. [E7](../../experiments/scale-results.md)
qualified three physical groups for a six-hour window. Retain the simple
pull queue. A third worker added 30% throughput for long probes at a
13.33% reduction in completions per machine-hour. Use it when capacity
is spare and earlier completion matters. For the short fixed batches use
two workers. The last receipt came from the third worker in every triple
batch and aggregate throughput fell by 7.78%. A future scheduler study
would need identical inputs and assignments varied independently.

The [4g comparison](../../experiments/blood/results.md) closes the
bounded language study with option A. Keep Rust. Equal serial decisions
did not produce the required joint gains. Separate Windows handles were
promising on one host. Leave them in the disposable experiment pending
a reproducible CPU and latency result. Keep the 5a priority unchanged.
