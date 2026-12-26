# 0002 · Dense, read-only snapshot v1

Accepted for the synthetic file reader. Preserve this format and its
format tests independently of the [proposed v2 layout](0003-tiered-roadmap.md#layout-and-manifest).

The file holds two equally sized datasets (1, 2), each with relation 1 and
zero-based contiguous pages. Limit each half to 32,768 pages. Every integer is
little endian. At offset zero write ASCII ANDARP01, u32 page size 8192, u32
half length in pages, u64 generation and u64 checksum of the preceding 24
bytes. Reject a mismatch with the caller's expected layout or length.

For index i = (dataset − 1) × half + block, read 8,192 arbitrary payload bytes
and an 8-byte checksum starting at 32 + 8200 × i. Define H(s, bytes) as FNV-1a
64 with the offset basis XOR s. The header uses seed zero. A page uses
H(H(generation, u64(i)), payload). This detects accidental damage and misplaced
records. It provides no protection against malicious modification. Unaligned
records can increase device work. Count the checksum in file bytes.

Use a new path and a unique generation per source. Open only after successful
creation. Keep the file immutable for its lifetime. There is no publication
protocol, writer coordination, crash recovery or in-place repair. Restart
by opening an intact file with an empty cache. Future formats require a new
magic and independent tests. Retain the original source for rollback.
