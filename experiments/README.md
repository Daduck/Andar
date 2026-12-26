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
