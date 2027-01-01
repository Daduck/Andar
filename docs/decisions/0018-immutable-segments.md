# 0018. Keep immutable segments experimental

## Decision

Implement the [6a layout proposal](0003-tiered-roadmap.md#layout-and-manifest)
in a separate Rust module. Retain ANDARP01 as the default. Keep the
original data and old generations. There is no conversion on open.
The [buffered sweep](../../experiments/segments.md#result) found
substantially fewer range calls but little byte reduction, higher
metadata cost and no observed latency improvement. Do not select a
segment size for production or introduce a new tier on that evidence.

## Format contract

All integers are little endian. Each version has a directory named by
a pair of 16-digit lowercase hexadecimal numbers separated by a hyphen,
cluster first. Within a version the sorted, unique page address is
five u32 fields for tablespace, database, physical relation, fork and
block. The manifest contains the following fields in order.

| Bytes | Contents |
|---:|---|
| 8 | ASCII ANDARP02 |
| 16 | Cluster and generation, each u64 |
| 8 | Segment capacity in pages and total pages, each u32 |
| 28 per page | Address followed by the u64 page checksum |
| 8 | Checksum of the preceding manifest bytes |

Use raw 8,192-byte pages. Accept 1 through 65,536 pages and capacities
of 32, 128, 512, 2,048 or 8,192. Entry i belongs to file number
floor(i / capacity), in decimal padded to four digits with suffix
`.raw`. Its offset is (i mod capacity) times 8,192. The tail has no
padding. This fixes the codec, stored and decoded lengths and offset
without per-page fields. Offsets are 4 KiB aligned within the file.
All reads are buffered. Address and length checks precede any range
I/O. Return all requested pages or an error, even across a file boundary.

The existing seeded FNV-1a checksum detects accidental damage. Start
at seed zero for metadata. Seed the page checksum successively with
the hash of the first 24 manifest bytes and the hash of the address.
Use trusted local files only. There is no authenticity guarantee.

## Publication and recovery

One externally serialized writer stages a new directory, syncs its
files and checks the manifest, lengths and every page before publication.
The 48-byte CURRENT pointer contains the first 24 manifest bytes, a
nonzero u64 publication epoch, the manifest checksum and a final u64
checksum of the pointer prefix. Sync CURRENT.next and replace CURRENT
with a same-directory rename. A leftover scratch file is invisible.
Never infer the latest generation by directory order. A bad CURRENT
is an error. Rebuild a failed stage with a new identity.

Pin a reader by the exact published identity, including epoch and
manifest checksum. Retained versions let existing readers finish after
a switch. To roll back, verify the earlier generation and publish it
again with a new epoch. An old request cannot become current merely
because the same bytes return. An external comparison must check the
publication again when matching the reply.

This covers a process exit on the tested local filesystem. Power loss,
directory durability, concurrent publishers, reclamation and a live
PostgreSQL invalidation mechanism remain open. The
[observer decision](0016-range-observer.md) still governs live work.
