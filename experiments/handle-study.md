# 6a.1 · File handle reuse

## Registration

[6a](segments.md#result) cut range calls but increased both medians.
Hypothesis: opening each segment on every read explains part of the
regression. Holding the decoder and layout fixed, reuse up to 1, 8 or
64 segment handles per snapshot. Compare to the existing zero-retention
path. Include ANDARP01 as a separate reference. Keep v1 authoritative.
The experiment must preserve snapshot isolation, checksum verification,
all-or-error reads and rollback. Close a colliding descriptor before
opening its replacement. Serialize access within a slot. Retain the
file belonging to the pinned generation even after a later publication.

Use the 8,224-page fixture, a 1 MiB segment, 8 KiB points and contiguous
16-page ranges. Use both scattered and repeated hot reads, including
crossings. Seed 42 for calibration and 43 through 47 for pairs.
Each run has 512 points or 256 ranges and one identical untimed warmup.
At each depth, partition by ordinal across 1 and 16 closed-loop readers,
with 4 diagnostic. Start with fresh readers. Check all bytes against
the generator. Keep setup and verification outside latency samples.
No OS cache reset. Perform all comparisons within each host.

Run A/A first. Compare phase timers on and off separately. Record
manifest lookup, allocation, file selection/open, positioned I/O and
verification. Use a separate in-memory copy control because the raw
reader reads into the result. Check file-open counts independently at
depth one. For each alternative alternate order against zero retention
across five pairs. Primary outcome is lower point median latency,
with range median, p99 and throughput as controls. Report all paired
changes, median and quartiles. Treat a cell as inconclusive if absolute
A/A change exceeds 5% or the interquartile range spans zero. Require a
median gain above 5%, lower quartile above zero and no median p99 or
throughput regression over 5% before recommending a change. No default
switch on one platform. Stop on corruption, incomplete runs or accounting
errors. Bound each host to 1 GiB of files and 20 minutes per sweep.
Never overlap with SQL measurements on the same host.

## Run and audit

Use a fresh directory and an exclusive worker. Capture stdout as ASCII
or UTF-8. Stop the executable at 1,200 seconds. Run from a clean locked
release build on the measurement host. Audit on a separate controller.

```sh
cargo build --locked --release --example handles
target/release/examples/handles runs/handles > runs/handles.txt
python -m lab.handles runs/handles.txt
```

The Python audit reconstructs the schedule, read calls, warmup and
serial misses. Parallel misses depend on scheduling. The phase controls
use seed 42. A/B estimates use uninstrumented calls only. A positive
latency change means (reference − candidate) / reference. Throughput
uses (candidate − reference) / reference. v1 issues sixteen individual
page reads for a range. This comparison includes assembly into the same
size output. The calibration copy control uses a hot buffer.

## ARM64 result

At `4cbfdbb` the [48 paired comparisons](handles-arm64.md) on macOS
covered every depth, width and locality. A packaging failure before
checkout produced no measurements. Rebuilding the source packet with
its root tree allowed the full run. Two controller audits matched.

At depth one, 64 slots cut scattered point opens from 512 to 2 after
warmup. The paired median latency gain was 45.79% [44.94, 45.95],
from 14.792 to 7.875 µs across the five run medians. The independent
v1 arm gained 43.42% against its own zero-slot reference. This does
not establish that one of those two readers beats the other.

The zero-slot point calibration spent about 6.31 µs opening and
7.15 µs verifying. Lookup, allocation and release were 0.08, 0.11
and 0.28 µs. A separate 8 KiB copy cost 0.07 µs. The retained arm
still spent 7.18 µs verifying, with only 0.06 µs in open and reuse.
For scattered ranges verification cost about 121 µs, versus 9.08 µs
opening and 1.00 µs for the separate copy. The range median improved
by 5.82%. Keep checksums. These are instrumented averages and a
separate control, not an additive decomposition of the paired medians.

With sixteen readers the 64-slot scattered point gain reached 82.18%.
One slot serialized unrelated readers and was 324.60% slower. Eight
slots also regressed on that workload. Four-reader hot points failed
the 5% A/A gate. Sixteen-reader hot ranges improved at the median
but p99 worsened 21.90% with 64 slots. Keep reuse experimental and
zero retention by default. Test slot conflicts before choosing any
default. Do not infer a format change or device speedup.

## Windows result

On a separate Windows x86-64 host, after SQL work and guest shutdown,
we used the same `4cbfdbb` source packet and a locked release build.
A launcher treated compiler output on stderr as a terminating error.
The first 554 lines parsed but the supervisor could not confirm exit
or a final clean tree. Preserve this unqualified run separately
(SHA-256 `52003a74219cb520e7c07041145fb58091ae016fedd6c1316c3a9932e79433b0`).
Before evaluating timings we specified one full replacement using
quiet Cargo output and explicit exit capture. Both admission checks
passed. The replacement exited cleanly and both controller audits
matched. No samples were combined.

In the [Windows sweep](handles-windows.md) 64 slots again reduced
scattered serial opens from 512 to 2. Run medians fell from 48.5 to
10.6 µs, a paired gain of 77.96% [77.73, 78.48]. A/A was −4.83%,
close to the 5% threshold. The zero-slot calibration attributed
25.52 µs to open and 8.71 µs to release per point. Allocation cost
3.04 µs, verification 6.77 µs and the copy control 0.11 µs. Phase
timers moved the control by 5.95%. Use these figures as diagnostics.

The same 64-slot arm improved scattered point median latency with
16 readers by 82.73%. At that depth the scattered range median improved
25.05% but p99 regressed 5.83%, outside the guard. Hot points at 16
readers failed A/A. With only one slot the four-reader scattered point
median regressed 289.46%. At sixteen readers that slot even improved
the median while p99 regressed more than eightyfold. A median-only
policy would hide this failure.

The two platforms support investigating bounded reuse, with different
tail failures. Keep zero retention as the default. Neither trial
isolates the effect of replacing v1 in an application.
