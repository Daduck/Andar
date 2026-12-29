# 7a follow-up · Reopen through the Rust cache

The two frozen exports at `b1f0d23` verified through Snapshot. Exercise
Reader too, before any adapter design. No new SQL or live file access.
Use the same pinned manifests, same 454 residency observations per
fixture in their stored order and same 225 distinct main-fork pages.
This is a deterministic offline regression workload. It is not the
original access trace, and the ordering cannot support a performance
recommendation.

On each generation use a new LRU at 1 MiB and 4 MiB including the
reader's fixed allocation. Hypothesis: the larger budget holds the
observed working set and serves all 229 repeats from cache. The smaller
one may evict pages between consecutive scan samples. Compare every
answer byte for byte with the serialized original and every hit or
miss with an independent Python LRU given the reported capacity.
Require no shared-flight result on this serial replay, no padding
reads, zero mismatches, bounded allocation and identical outcomes
on fresh reopen. Keep results separate by generation. Use two passes
per budget in independent processes, one slot and at most one minute
per process. Preserve both archives and the original receipts.
