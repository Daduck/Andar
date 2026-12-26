# 4b · Policy study protocol

**Predeclared before evaluation.** At depth 16 under WSL2 the old detector
admitted a median 30,438 scan pages in observed order versus seven in
original order. A bounded window might recover protection. A reuse rule
might handle shuffled scans better but lose on shifts. The null result is
to retain current policies. The [candidate decision](../docs/decisions/0006-policy-controls.md)
fixes both choices. Do not select a different parameter after seeing results.

1. Gate all paths on identity, payload, pin, capacity and trace checks.
2. Run deterministic v2 controls for seeds 42 and 17. Replay aligned,
   shuffled groups of 4, 16 and 64 B requests, fully shuffled B, repeated
   and alternating ranges, shifts during and after a scan, recurring hot
   pages, uniform and A alone. Run the exact detector, window-32,
   resident-2q, LRU, CLOCK and uncached. Report matched byte budgets of
   16 and 32 MiB for small, including all cache state and flights.
3. On stored v1 small mixed seed 42 depth 16 scan-resistant records,
   replay original, dispatch and lookup sequence at 32 MiB. Keep warmup
   separate. A counterfactual replay cannot establish concurrent latency.
4. Use uninstrumented buffered file pairs on small seed 42, 32 MiB,
   primary depths 1 and 16 and diagnostic depth 4. Primary workload is
   mixed. Test the same controls under controlled disorder and reuse.
   Reserve seed 101 for independent confirmation. Keep machine profiles
   separate. Use the same physical host for each pair and avoid competing
   jobs. Report which cells were run. No extrapolation to untested cells.
5. Freeze LRU or CLOCK by lower median bytes from three separate
   calibration pairs per workload, depth and budget. Break ties with LRU.
   Use five A/A pairs and five alternating pairs per comparison. Apply
   the existing [noise rule](README.md#comparison-protocol) and show
   individual results. Keep instrumentation overhead pairs separate.
   Do not pool unlike machines, seeds or parameter sets.

Require complete responses, at least 20% lower file bytes on mixed,
at most 5% median loss in A p99 and throughput per control and at most
10 seconds per B scan interval on these profiles. Inconclusive timing
cannot pass. Record all losses. A-only workloads have no scan deadline.
Allow at most 12,000 worker seconds, 220,000 lane seconds, 768 MiB peak
benchmark RSS and 12 GiB retained evidence per physical host for the
study. Reserve time for confirmation. Use bounded subcampaigns and
explicit attempt limits. No claims of physical or SQL improvement.
