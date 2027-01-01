# 6a.2 · Contention at a fixed handle cap

## Registration

[6a.1](handle-study.md) exposed severe contention with one slot
and a tail penalty even with 64. Hypothesis: holding a shared read
guard instead of an exclusive guard for positioned I/O helps readers
of the same segment. Two ways per set may further reduce conflicts
but can also serialize replacement on an unrelated segment.

Keep the direct mutex reader as reference at both 8 and 64 handles.
Compare a shared one-way table and a shared two-way FIFO table at
the same caps. Keep immutable generation ownership, checksums and
all-or-error reads. Never open a replacement until the displaced file
has closed. No process-wide handles. No format change.

Use the same 8,224-page fixture, 1 MiB segments, 512 points or 256
16-page ranges, scattered and hot, depths 1, 4 and 16. Use a fresh
reader per arm and a complete untimed warmup. Check every byte after
each pass. Use seed 48 for A/A and lock profiling, then five paired
seeds 49 to 53 with alternating order. Keep lock acquisition time,
opens and request counts separate from uninstrumented timing. Recount
serial opens, calls, percentiles and throughput independently. Record
child process CPU per sweep including preparation and verification.
One sweep each on ARM64 macOS and x86-64 Windows. Limit each to 20
minutes and 1 GiB of files. Do not overlap any SQL or other heavy
work on the measurement machine. Stop on mismatch or lost supervision.

Primary workload: 16-reader hot range p99 at 64 handles. Report paired
p50, p95, p99 and throughput changes with inclusive quartiles. Use
sorted sample index floor(p times count). Positive favors candidate.
Reject interpretation if absolute A/A median drift exceeds 5% or the
primary interquartile range spans zero. Require a median p99 gain above
5% with positive lower quartile on both hosts. Veto a default change
if any matched cell shows a p50, p95, p99 or throughput loss above
5% at the paired median, fails A/A or has incomplete evidence. Never
pool absolute timings. Keep zero retention as the normal reader until
a separate decision also compares it to the selected configuration.

## Capture and replay

Use the approved host supervisor, a fresh root and a clean, locked build.
Capture once per host. Retain the raw samples and CPU receipt. Compare
the second evaluation with the original on each host and the controller.

```sh
cargo build --locked --release --example handles
python -m lab.contention runs/contention --capture > runs/first.json
python -m lab.contention runs/contention > runs/replay.json
```

The final profile bucket measures acquisition including the transition
from shared to exclusive on a miss. The remaining seven follow 6a.1.
Per-cell latency is in ns. Eligibility covers one host only.
