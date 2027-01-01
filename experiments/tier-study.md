# 6b · Local cache tiers

## Registration

Hypothesis: a disposable second tier can reduce source bytes when
repeated data exceeds the RAM budget. Single-pass scans and sets larger
than both caches may increase writes without saving any source bytes.
Use [the tier proposal](../docs/decisions/0003-tiered-roadmap.md#proposed-read-path)
and the [comparison protocol](README.md#comparison-protocol).

Model source alone, RAM over source, and RAM over disposable storage
over source. Keep RAM identical in the last two. Start empty. Use
8 KiB pages and inclusive copies. Separate admitting scans on first
access, bypassing scan pages and requiring repeat evidence. Bound the
history and charge it, per-entry metadata and scratch buffers before
computing capacity. Report effective slots, duplicated bytes, source
bytes, writes, reads, hot-tenant misses and amplification separately.
Use RAM budgets 128, 512, 2048, 4096, 8192 and 16384 MiB, disk twice
RAM. Model large regular traces with fixed-size groups of pages to keep
controller usage bounded. No allocation of the modeled budgets.

Use five fixed seeds 43 to 47, with a hot tenant and a competing scan
tenant. Include one pass, two passes that fit RAM, two that fit only
disk, and two that exceed both. Use a separate calibration for any
policy choice. Validate small cases with an independent implementation.
Require identical bytes on replay and deterministic counts. Stop on
any discrepancy, unaccounted copy or budget violation.

Proceed to a bounded local file prototype only if the disk-fit case
saves at least 20% median source bytes versus RAM at equal admission,
without increasing hot misses and with no more than two payload bytes
written per source byte. Include losses outside that case. Use the
same immutable reference and a fresh disposable file, separate logical
and physical counters, and do not infer device traffic from the OS
cache. First exercise small files and explicit fault injection, then
a 128 MiB RAM budget if spare capacity permits. Cap files at 2 GiB and
individual trials at 15 minutes. Defer at pressure or user activity.
No remote object service or paid infrastructure. Larger physical
budgets require fresh resource checks and sufficient headroom.
