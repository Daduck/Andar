# 5c follow-up · Direct read width

The first [registered run](io-study.md) at `628665b` found 512-byte
offset and 4-byte memory alignment on this guest. At 160 MiB the
direct control charged 96 MiB per pass for 64 MiB payload. This is
a new diagnostic, separate from the original observations.

## Registered before collection

Hypothesis: rounding v1 reads to the supported 512-byte offset
granularity reduces requested bytes from 96 to 68 MiB, but may leave
guest charges unchanged if a lower layer rounds them again. Compare
4,096-byte rounding (reference) and 512-byte rounding (candidate),
both O_DIRECT, on the same immutable snapshot at 160 MiB. Keep
4,096-byte aligned buffers. Before either path require the same statx
geometry and a rejected misaligned control. Any unsupported condition
ends the comparison without substitution.

Use the same generator, workload definitions, both depths, identical
full buffered warm pass before each arm, caps, counter checks and
resource ceilings as the initial study. New A/A seed 59100 and paired
seeds 59101–59105. Alternate reference first on odd seeds. Compare
process read_bytes, lower is better. Report cgroup results alongside.
Require all pairs, positive lower quartile, median at least 20%,
absolute median difference greater than A/A noise and agreement from
both counters for a lead. Flag any charge below the payload for review.
This tests rounding only. No timing, hardware or default policy claims.
