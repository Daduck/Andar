# 6b.1 · Sharded buffered file check

## Registration

[Model result](adaptive-tiers.md#simulation-result) predicts a cost
for late fills. Hypothesis: on a clean repeated stream, second touch
and adaptive will write scan data on the final pass without reducing
source reads relative to bypass. A sufficiently large disk with LRU
should turn the second scan into disk-cache hits. This tests application
accounting and correctness, with no speed threshold or promotion.

Use one private immutable ANDARP01 source per 128 MiB RAM shard.
Keep the existing per-reader bounds. The aggregate budget is the sum
of simultaneous shards, not a single global replacement domain. Give
each shard 160 MiB of local file cache and a 320 MiB source with
generation and ordinal encoded in each page. Deduct 2 MiB per shard
for admission history, fixed state and scratch in addition to the
reader's own conservative charge. Round RAM down to 64-page groups.

In each shard alternate a cycling 32-group hot set with 256 sequential
scan groups twice at seed 60. Rotate offsets by shard. Interleave shards
round robin. Check every page against the generator. Count source calls,
reads from the local cache, writes and final duplicates. Recompute all
counts and cache lengths independently from group order. One serial
sweep per size with four fresh arms. No concurrency claim. Use the
separate flight and error tests for overlapping requests. The source
is larger than the combined payload even though the active subset
fits on disk. A successful read must never depend on scratch surviving.

Start at 512, 1024 and 2048 MiB on the supervised ARM64 host. Consider
4096, 8192 and 16384 MiB in order where safe. Use an admitted Windows
host only outside SQL or other measurements. Require at least 4 GiB
of available memory in addition to the requested RAM and 20 GiB of
free space beyond the file bound. On macOS use free plus inactive pages,
normal pressure, AC, open lid, no paging and managed idle supervision.
Check before every size. Stop for activity, pressure, lost monitoring,
mismatch, file growth beyond 481 MiB per shard or 900 seconds per size.
Never drop the OS cache. File calls can be served entirely from RAM.

Reserve **50 GiB maximum logical experiment writes per physical SSD**
across all sizes, including interrupted attempts and source creation.
No retries. Reserve 770 MiB per shard up front. The full source costs
less than 321 MiB and the four cache arms at most 448 MiB together
because the working set fits in the local file cache. Abort on a
counter discrepancy. Keep the remaining margin for metadata and
receipts. Count fixture bytes separately from scratch writes. Do not
infer controller wear, actual device bytes or cache residency. In
particular, 16 GiB cannot fit this write envelope. Retain all sizes in
the model and record deferred sizes explicitly.

## Procedure

Use a fresh private directory and the external resource and write
checks above. The example creates and removes only its own scratch
and synthetic sources on success. Keep the CSV, checked summary and
supervisor result. Check the returned files against their SHA-256
digests and re-evaluate the CSV on a second machine.

```sh
cargo build --offline --locked --release --example adaptive_files
target/release/examples/adaptive_files runs/fresh 512 > runs/shards.csv
python -m lab.adaptive_files runs/shards.csv 512
```

## Results

At `52d119d`, the ARM64 host completed 512, 1024, 2048 and 4096 MiB
and the Windows worker completed 8192 MiB. All 496 shard and policy
rows matched the controller's independent recount. Each shard had
15,744 RAM page slots and a 131,832,640 byte reservation. The extra 2 MiB
allowance stayed outside the reader. Across the four arms each shard
received 262,144 requests. Every returned byte was checked.

| RAM MiB | Shards | Source payload GiB | LRU source MiB | Other arms, source MiB each | LRU, second or adaptive writes MiB each | Bypass writes MiB |
|---:|---:|---:|---:|---:|---:|---:|
| 512 | 4 | 1.25 | 576 | 1088 | 576 | 64 |
| 1024 | 8 | 2.5 | 1152 | 2176 | 1152 | 128 |
| 2048 | 16 | 5 | 2304 | 4352 | 2304 | 256 |
| 4096 | 32 | 10 | 4608 | 8704 | 4608 | 512 |
| 8192 | 64 | 20 | 9216 | 17408 | 9216 | 1024 |

The LRU arm read 128 MiB from scratch per shard. The other arms read
none. Second touch and adaptive wrote nine times as much as bypass
for the same source traffic. All arms sourced 16 MiB of hot pages
per shard. Every final RAM page had a duplicate on disk. Combined
logical source creation and scratch writes were 45.02 GiB on ARM64
and 48.02 GiB on Windows. The 16 GiB size would require a reservation
over 96 GiB and remains simulated only.

These are scaled copies of one schedule. The counters verify the
late-fill mechanism. They do not predict the best cache size for
one fixed database. The OS may satisfy file reads from memory. No
request rate, latency or physical SSD result follows from these counts.
