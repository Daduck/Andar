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

## Results

Both supervised sweeps used `9237762`. Local replays on the measurement
hosts and independent controller recounts matched. Each sweep contains
600 passes after warmup. CPU for the full child was 47.66 s on Windows
and 27.95 s on macOS, including setup and verification. These are
separate accounting totals. Primary changes below are percentages
relative to the corresponding direct reader on the same host.

| Host | Ways | p50 | p95 | p99 | p99 Q1 to Q3 | Throughput | Verdict |
|---|---:|---:|---:|---:|---:|---:|---|
| Windows | 1 | +1.95 | +11.81 | +23.59 | -3.3 to +29.5 | +4.01 | inconclusive |
| Windows | 2 | -1.34 | +4.13 | +5.05 | -14.5 to +17.3 | +5.17 | inconclusive |
| macOS | 1 | 0.00 | +15.71 | +5.26 | -54.5 to +34.9 | -11.07 | inconclusive |
| macOS | 2 | -0.13 | +23.44 | +54.46 | +52.0 to +58.2 | -20.90 | p99 gain, throughput veto |

A/A drift in the primary cell was 0.00% and -0.54% respectively.
Across 24 cells, 10 Windows and 6 macOS controls exceeded 5%.
Of 96 cell and metric combinations, one and two ways lost more than
5% in 24 and 27 on Windows, 11 and 14 on macOS. In the separate
primary profiles there were zero opens. Summed acquisition time
fell from 7,900 to about 36 microseconds on Windows and from 2,634
to about 23 on macOS. That mechanism alone did not guarantee improved
throughput. At 64 handles, scattered single-reader point p50 changes
were 0.00% and +1.72% on Windows and +0.54% and 0.00% on macOS.
These are comparisons to retained handles. They do not re-establish
the [earlier](handle-study.md) improvement against no retention.

Keep the alternatives opt-in. Test longer steady-state windows and
reader scheduling before adding more replacement strategies.
Raw sample SHA-256, Windows then macOS:

```text
86b49f0f499a4de3cbd67b8c2ed2a01248c270aea400d81e858c060e32bf16d4
adfa01052698dafb888d92f96ed64ed0283e0b3961ac880068fa68cdbfac9b92
```

## Longer window diagnostic

Hypothesis: assignment by request index modulo 16 pins each reader
to one relation. Contiguous chunks mix both relations within each
reader and may change tail latency. Hold the 64-handle two-way table
fixed. Compare the original striped assignment to equal contiguous
chunks of the same 2,048 hot 16-page ranges at depth 16, eight times
the original count. Never compare the new timings directly with the
old sweep. The pairing tests scheduling only.

Use the same fixture and full untimed warmup, independently recount
calls and verify every returned byte. Keep all 16 readers alive
through each pass, outside the separate byte verification. Cap the
retained payload at 256 MiB per pass and files at 1 GiB. Require
at least 4 GiB free memory before starting. Use one A/A pair at seed
66 and five alternating pairs at seeds 67 through 71, striped first
on odd seeds. Apply the same metrics and vetoes as the primary
registration above. One sweep per host, 180 seconds maximum each,
only in spare capacity. Stop on lost supervision, timeout or mismatch.
Record process CPU separately from request times. This diagnostic
cannot change the default.

## Assignment result

At `480da91`, build the same example as above. Replace
`--contention` with `--schedule` on the binary, or use
`python -m lab.contention runs/assignment --schedule --capture`
and repeat without `--capture` for offline verification. Use a fresh
directory for each host. Both sweeps replayed exactly. The Windows
run used below-normal priority on the controller. No cross-host
comparison of absolute timing or CPU cost.

| Host | A/A p50 | p50 | p95 | p99 | p99 Q1 to Q3 | Throughput | Sweep CPU s |
|---|---:|---:|---:|---:|---:|---:|---:|
| Windows | -4.47 | -5.40 | -17.68 | -10.19 | -43.04 to +15.48 | -3.23 | 9.188 |
| ARM64 macOS | +0.79 | -0.16 | -4.17 | -19.15 | -23.17 to -16.53 | -0.73 | 7.304 |

Timing changes are percent. Positive favors chunks. The Windows
primary interval crossed zero. The ARM64 primary interval was wholly
negative. Both failed the p99 loss veto. Retain the striped reference
and unchanged handle defaults. The new windows cannot isolate the
effect of length relative to an earlier run.

Raw SHA-256, Windows then ARM64

```text
04b215f35f20dd5e4a465a4fadca5b05025921b9747cec72de1210d307ee0c00
101c1ee05c9c67ddbc9b8f348691fc61db72beb7f4f4374dc33796752b970d38
```
