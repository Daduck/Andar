# Reading a run

The preselected comparison is [total source bytes](../docs/decisions/0001-lab.md).
See the [workload contract](../workloads/README.md) for generation and scheduling.

LRU promotes hits and admissions. CLOCK starts at slot zero, sets the reference
bit on insertion and hit, and clears a set bit on its first unpinned pass.
This is a synthetic second-chance model. The candidate uses LRU but skips fills
from the eighth consecutive ascending page in a stream. A discontinuity resets
the detector. Its 16 direct-mapped entries can forget a stream. Hits still
promote pages. Pinned slots survive eviction. When no slot is available the
request completes directly from the source.

Each run reserves a fresh directory. The two fixed profiles bound output
below 64 MiB per simulation. run.json records inputs and environment, with null
for unknown host properties. results.jsonl includes warmup and a recovery
subset of the after period. Exclude both rows from totals. For controls without
a scan, during is the corresponding middle interval. summary.csv includes
all measured requests. rereads.csv identifies each miss after an earlier load,
including warmup history. report.html uses 64 equal logical ranges for the maps.
Metadata counts inline cache state and arrays excluding the simulated payload,
allocator overhead and evaluator. failures.jsonl must be empty on success.

Keep raw output local. A replay verifies deterministic artifacts against the
generator and policies in this checkout. It cannot authenticate provenance.
For timing claims use an A/A check then at least five alternating pairs, report
median and spread, and keep hardware, warmup and offered load fixed. Never
clear a shared host cache for a trial. Candidate code has no permission to
edit the evaluator in future automated trials. A restricted process and
independent verification are prerequisites for running untrusted proposals.

## Buffered file protocol

The file command generates the same mixed trace and a fresh [snapshot](../docs/decisions/0002-snapshot.md).
The generation is the seed. Pages cycle through a repeated word, short
repeated runs and pseudorandom words. A separate pass regenerates expected
words by key without consulting the file or cache. It checks all stored pages
and every response for each policy and depth before timing. Timed readers
still verify the record checksum on every file read. The full byte oracle
runs outside timing.

Each child opens a fresh reader, warms on the A prefix and then measures the
rest. Run LRU twice, direct file access, CLOCK and the candidate in that order.
Direct means buffered I/O without an AndarDB cache. Each closed-loop worker
claims its next event from one atomic counter. Latency starts at dispatch
and includes lock, shared-read and file waits. No external arrival queue or
deadline is modeled. Throughput includes thread startup and sample collection.
At depths above one, observed order can vary. Always check completion counts.

Each cache charges inline state, fixed buckets, slots and 16 in-flight buffers
to the budget. A full flight table returns WouldBlock for a new distinct miss.
The mutex covers cache bookkeeping and page copies. I/O runs outside it.
Followers share a result or error. Unwinding a leader wakes its followers.
There is no timeout for a stalled OS read. The engine returns owned pages.
Caller stacks, allocator overhead, the OS cache, event vectors and measurement
buffers are outside the cache budget. Peak resident memory is process-wide.

Each result row records A, B and combined nearest-rank percentiles, warmup,
cache hits, shared completions and file reads. A file read requests 8,200
bytes including integrity data. Header, setup, full validation and log traffic
are excluded. CPU is the process-time delta around execution, sampled by a
helper outside wall timing. Short trials can fall below clock resolution.
Linux uses procfs and Windows uses process counters. Unavailable metrics are
null. Verification checks the snapshot, trace, answers, matrix, counts, cache
budget and summary, then replays serial hit counts. Timings and concurrent
interleavings cannot be reconstructed. Verify on the originating build and OS.

The separate codec command uses the same candidate in a single-threaded cache
without synchronization or flight buffers. It compares 8 KiB raw slots with
4 KiB LZ4 slots, charging the encoder table and scratch space to the same cap.
Oversized entries bypass admission. Compare only these two rows with each
other. Both run full byte verification before measurement.

See [first results](first-results.md) for positive and negative observations.
