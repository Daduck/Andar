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
