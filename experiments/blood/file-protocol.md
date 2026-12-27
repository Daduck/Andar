# Native file comparison

This refines the [4g protocol](../scale-language.md) before timing.
Keep Rust's existing release engine as the reference. The Blood reader
uses a dense slot index, packed hints and explicit page copies. Include
the entire cache state in 32 MiB. Count transient per-reader request and
answer buffers separately and report process peak memory. D1 begins
with identical slots. Reserve the complete flight pool for concurrent
tests and report any capacity mismatch. A different capacity, missing
metric or different delivery guarantee limits the claim.

Use immutable small snapshots and canonical v2 inputs. Both engines must
validate every synthetic word, checksum and identity before timing. Use
a fresh reader per member, 20,000 warm requests and one measured epoch.
Time page delivery without the independent synthetic byte oracle. Return
a complete page for each request. Require a preflight for each policy,
input and depth. Every measured sample must account for the original
request. Require concurrent overlap for D4 and D16. Keep observed order
diagnostics separate from latency data.

1. Exercise direct, LRU, CLOCK, Q2, second-4096-8 and weigh-3. Check
   all 12 workloads at seed 921011. The simulator used the same
   development seed. Do not select any new policy.
2. Use weigh-3 for paired inference. Prioritize mixed and repeat at
   both primary depths, then the remaining workloads in the order
   defined in check.py. Use diagnostic seed 42 for mechanism checks
   and depth four. Reserve 931021 for independent confirmation only
   after the development gates pass. Keep every failure.
3. For each qualifying cell first run five alternating pairs of Rust
   against itself, then five of Blood against itself, then five
   alternating Rust and Blood pairs. Start with the reference first.
   Use unrounded signed relative improvements. Compare the inclusive
   IQR with the larger of the two absolute local A/A quartile bounds.
   Bounds over five percent leave the metric unresolved. Compare
   deterministic byte counts exactly at identical D1 capacity. Never
   pool raw samples across computers.
4. Use monotonic wall time, nearest-rank percentiles and scan span
   from the first B start to the last B completion. Count 8200 bytes
   per source read. For CPU and peak RSS compare whole native process
   measurements on each host. Label process CPU separately from
   timed-region CPU. Preserve differences in harness work, including
   initialization, sampling and reporting. No inferred device reads.
5. Budget 1,200 seconds initially for correctness and compilation,
   4,800 for direct comparisons and 1,200 for confirmation and
   diagnostics out of the 7,200-second language allocation. Record
   consumption and reallocate only unspent time. Stop on invalid
   evidence or resource exhaustion. Do not downgrade correctness to
   complete a timing matrix.

## Resource forecast for E7

The previous pool completed 50 sustained probes in addition to the
independent panels. A stream of 160 per configuration leaves headroom
even at three times that probe count. The previous ten two-job blocks
charged 802 Windows seconds including dual work. The new short controls
assign 66 jobs to that host. Simple proportional scaling suggests
roughly 3,530 seconds plus 64,800 scheduled seconds. This leaves about
5,170 group seconds for drains and variance. This is a forecast.
Observe the real ledger and apply the 73,500-second cap even if the
final control must end early.
