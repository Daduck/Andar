# Backlog

See [plan](PLAN.md) and [results](experiments/first-results.md).

## Next experiment

- Capture the order seen by the detector at depth 16. Replay it and the
  original mixed order with identical capacity. Count scan admissions, A
  misses and bytes for both, then measure observation overhead separately.
- Profile time spent waiting for the cache mutex and copying pages. Include
  the uncached path in every comparison. Keep the 5% p99 and throughput
  limits open until at least five alternating pairs support a conclusion.

## Independent checks

- Reproduce logical results on ARM64 and repeat the SQL control on another host.
- Measure isolated Linux device traffic with a working set larger than RAM. Compare I/O modes separately when supported.
- Run paired randomized trials with uncertainty estimates before selecting a default. Include repeated scans and changes of locality.
- Investigate overflow handling only if a variable-size layout can justify
  its bookkeeping. The first fixed-slot LZ4 experiment lost. Defer Zstd
  and asynchronous I/O until profiling identifies a reason to add them.

## Integration boundary

- Require a frozen generation and complete physical page identity before shadow reads. Measure forwarding overhead before choosing FFI.
- Design crash recovery and WAL ordering separately before considering writes.
