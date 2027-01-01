# 6b · Local cache tiers

## Registration

Hypothesis: a disposable second tier can reduce source bytes when
repeated data exceeds the RAM budget. Single-pass scans and sets larger
than both caches may increase writes without saving any source bytes.
Use [the tier proposal](../docs/decisions/0003-tiered-roadmap.md#proposed-read-path)
and the [comparison protocol](README.md#comparison-protocol).

Model source alone, RAM over source, and RAM over disposable storage
over source. Keep RAM identical in the last two. Start empty. Use
8 KiB pages and allow duplicate copies. Separate admitting scans on first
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

## Fixed trace and accounting

Each modeled group is 64 consecutive pages, touched together in order.
Use exact LRU on groups with identical admission at both levels. Charge
a conservative 96 bytes per page for each level's directory, 64 bytes
per page in a two-RAM-capacity repeat history, 1 MiB for scratch and
in-flight reads. Reserve those bytes even for simpler policies so each
cached arm has the same effective payload capacity. These are modeled
reservations. Measure actual allocations separately in the prototype.

Alternate one hot group with one scan group. The hot set is one eighth
of effective RAM. Rotate the first hot group and the first scanned group
with seed, retaining the scan order between passes. Use one pass at
1.5 times RAM, two at 0.5, 1.5 and 2.5 times RAM, and a third pass at
1.5 times RAM to expose repeat admission. Ratios use the number of
whole groups, rounded down. Use the same input sequence for source,
RAM and tiered reads. Count the final overlap of retained copies and
report each payload budget. The registered disk-fit gate uses two
passes and admit-all LRU for both arms at every size. No selection.
Model running limit is 10 minutes per invocation. Discard no losses.

## Model decision

At `d8c88a0` two ARM64 invocations produced identical reports. All six
admit-all disk-fit comparisons passed. Median source savings ranged
from 48.00% to 48.01% across budgets. The seeds rotate group identities
and produce the same LRU distances. They are deterministic coverage
checks, not independent samples of real user traffic.

At 128 MiB the model retained 241 groups in RAM. For the disk-fit
case 722 MiB of requests needed 376 MiB from source with RAM alone,
195.5 MiB with the extra tier and 195.5 MiB of writes. Both incurred
15 MiB of hot misses. At one pass the extra tier wrote 195.5 MiB
without reducing source reads. Beyond both tiers it wrote 617 MiB
with no savings. Bypassing scans cut these writes to 15 MiB but lost
all disk-fit savings. Second-touch admission helped on a third pass.
Proceed to a file experiment only. No timing or physical benefit follows
from this result.

## File registration

Replay the same seed rotations and five workloads with individual
8 KiB pages using the immutable v1 file as oracle. Compare uncached
source, RAM LRU, and RAM LRU with a private file over the same source.
Use admit-all, the registered gate policy. Require the exact modeled
counts including final overlap and hot misses. Verify every byte against
the generator. All accesses are serial in the accounting trial. Use
a small 8 MiB RAM control before the 128 MiB trial at twice that disk
cap. Match effective RAM slots to the model. Reserve the unused history
budget and bound real directory, scratch and flight storage. Enforce
the disk limit with fixed page offsets and keep checks in memory.
Drop the index on restart. Corrupt or incomplete copies must lead
to verified source data or an explicit error. Never reuse an earlier
generation's disk state. Exercise full-disk failure by injection without
filling a system volume.

Recompute all rows independently. Keep partial trials and stop on
failed integrity or capacity checks. File payload counters do not
establish hardware traffic. Report storage medium where verified.
Do not reset host caches or rank wall-clock performance in this trial.

## Reproduce

Use the exclusive worker and offline Cargo cache. Capture stdout as UTF-8.
Set the registered time limits on each command and start with empty paths.
Check the model gate before either file trial. Require a successful first
audit and a new activity and resource check before the larger trial.

```sh
python -m lab.tiers > runs/model.json
cargo test --locked -p andar-core --lib
cargo build --locked --release --example tiers
target/release/examples/tiers runs/small 8 > runs/small.csv
python -m lab.tier_files 8 runs/small.csv
target/release/examples/tiers runs/medium 128 > runs/medium.csv
python -m lab.tier_files 128 runs/medium.csv
```

The file arm starts with one immutable source, an empty RAM pool and
a new private file for each sequence. It retains both copies on fill.
A RAM hit does not refresh the disk entry, so either copy can outlive
the other. The file is discarded after the row. The caller owns cleanup
after a failed run. Never open or truncate a previous cache file.

## Results

The model digest was
`418bf322bce8403939ef2f008fe3c74b393b5bea1458981b3cd0160831dcc518`.
The two-pass disk-fit model scales its trace with each budget. This is
a capacity test, not a fixed population or a sizing recommendation.

| Nominal MiB | RAM groups | RAM source MiB | Tier source MiB | Saved |
|---:|---:|---:|---:|---:|
| 128 | 241 | 376 | 195.5 | 48.01% |
| 512 | 971 | 1516.5 | 788.5 | 48.01% |
| 2048 | 3891 | 6079 | 3161 | 48.00% |
| 4096 | 7785 | 12163.5 | 6325 | 48.00% |
| 8192 | 15572 | 24331 | 12652 | 48.00% |
| 16384 | 31146 | 48665.5 | 25306 | 48.00% |

At `312f3d9` both trials on macOS ARM64 used an internal SSD listed
under NVMExpress. The controller reproduced both audits byte for byte
after newline normalization. All 150 rows agreed, including hot misses,
duplicate payload, logical file size and every returned page. Each row
below represents five rotations with identical counters, in MiB.
RAM and tier columns count payload fetched from the source. Direct
equals total payload requested. Disk reads and writes count logical
payload in the extra tier. Duplicate counts are final, not cumulative.

| Budget | Case | Direct | RAM | Tier | Hot source | Disk reads | Writes | Duplicates |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 8 | Once | 19 | 10 | 10 | 0.5 | 0 | 10 | 6.5 |
| 8 | RAM | 12 | 3.5 | 3.5 | 0.5 | 0 | 3.5 | 3.5 |
| 8 | Disk | 38 | 19.5 | 10 | 0.5 | 9.5 | 10 | 6.5 |
| 8 | Over | 64 | 32.5 | 16.5 | 0.5 | 16 | 16.5 | 6 |
| 8 | Reuse | 57 | 29 | 10 | 0.5 | 19 | 10 | 6.5 |
| 128 | Once | 361 | 195.5 | 195.5 | 15 | 0 | 195.5 | 120.5 |
| 128 | RAM | 240 | 75 | 75 | 15 | 0 | 75 | 75 |
| 128 | Disk | 722 | 376 | 195.5 | 15 | 180.5 | 195.5 | 120.5 |
| 128 | Over | 1204 | 617 | 617 | 15 | 0 | 617 | 105.5 |
| 128 | Reuse | 1083 | 556.5 | 195.5 | 15 | 361 | 195.5 | 120.5 |

The small over-capacity case is instructive. The 16 MiB scan exactly
fits the disk once the hot group survives in RAM and loses its disk
copy. The 301 MiB scan at 128 MiB cannot fit. A combined working-set
size alone does not predict reuse. All successful admit-all fills write
one payload byte per source payload byte. Each source record also has
eight check bytes. The audit reports those separately from payload.
At 128 MiB, the disk-fit workload traded 180.5 MiB of source reads
for 180.5 MiB of cache reads **plus** 195.5 MiB of writes. Both files
were local and buffered. There is no evidence of improved latency,
reduced device traffic or a benefit over the operating system cache.

| MiB | Charged RAM-only bytes | Charged tier bytes | File trial SHA-256 |
|---:|---:|---:|---|
| 8 | 7775488 | 7892224 | `732e5cfa40cbc561b4ecfc2aa0cba92ea74f96578fc194e36b58d33799fb44da` |
| 128 | 128028160 | 129895936 | `cd04309235e4e68a0d001d005ddada7c4522182c5f539bca6e237e6e3df9418c` |

Charges cover the reader, payload arrays, directories, disk checks,
sixteen flight records and 48 KiB of scratch per leader. The auditor
also reserves repeat-history space against the budget. This excludes
the fixture, caller buffers, allocator overhead, stacks and OS cache.
Larger physical runs exceed the frozen v1 fixture size and the combined
file budget. Keep them modeled. Do not extrapolate performance.

## Controls and decision

The source owns the generation. No cache index survives restart.
Truncation, mismatched seals or a partial cache write disable the file
and leave the source authoritative. Tests inject a one-byte write and
a storage-full error. No system volume was filled. A short or corrupt
source returned an error. One transient retry is allowed at the fetch
boundary. Deadlines are cooperative around synchronous operations.
The pool limits concurrent fills to sixteen. Controlled same-key tests
shared a source failure across sixteen readers with no fill. The next
wave needed one successful source read and one write. A timed-out
follower left the remaining flight intact.

At 128 MiB the model shows the cost of bypassing all scans. It avoids
602 MiB of writes beyond both tiers, but on a RAM-fit trace it increases
source reads from 75 to 135 MiB. Second-touch admission on three passes
needs 376 MiB from source versus 195.5 MiB with immediate admission.
Keep the prototype for research only. Before adding policy complexity,
measure against an explicit source cost and device-write budget and
validate independent tenant schedules. No external service is needed.

## Fixed workload registration

The proportional sweep cannot show a capacity threshold for a given
database. As a secondary simulation, fix one 1 GiB hot tenant and one
24 GiB scan tenant. Interleave a hot group before every scan group for
two complete passes. This offers 96 GiB and 25 GiB distinct at every
budget. The hot group repeats after 2,048 scan groups. Use seed 43 only.
Changing the rotation adds no new reuse distances. Keep the same
capacity formula and disk limit. Run the six registered budgets plus
1 GiB. Keep admit-all, bypass and second-touch results in full.

Hypotheses: the hot set may still miss at 2 GiB with immediate admission
and almost no spare capacity. Bypass may protect it at a lower budget.
The 24 GiB scan can fit in the largest disk but in none of the RAM
configurations. Compare source payload, hot misses, cache writes,
disk reads and overlap against the same direct and RAM-only baselines.
Stop on byte imbalance, inconsistent capacity, different replay or
10 minutes per invocation. Use two ARM64 invocations and test tiny
traces independently. No device or elapsed-time conclusions.

## Fixed workload results

At `f33b451`, two runs of `python -m lab.fixed_tiers` on macOS ARM64
matched byte for byte. The original proportional report was unchanged.
Fixed report SHA-256
`1fd05958d338cbe5d48211878e0c8649514c858b03b9440c08ed91a3abbf07a8`.

All counters below are MiB. Direct demand was 98,304 MiB per row.
Hot columns count hot source misses in each arm. Disk reads, writes
and final duplicate payload apply only to the tiered arm. Policies
apply at both levels. Second-touch admission always admits hot data.

| RAM budget | Policy | RAM source | Hot | Tier source | Hot | Reads | Writes | Duplicates |
|---:|---|---:|---:|---:|---:|---:|---:|---:|
| 128 | all | 98304 | 49152 | 98304 | 49152 | 0 | 98304 | 120.5 |
| 128 | bypass | 98304 | 49152 | 98304 | 49152 | 0 | 49152 | 120.5 |
| 128 | second | 98304 | 49152 | 98304 | 49152 | 0 | 49152 | 120.5 |
| 512 | all | 98304 | 49152 | 98304 | 49152 | 0 | 98304 | 485.5 |
| 512 | bypass | 98304 | 49152 | 50176 | 1024 | 48128 | 1024 | 485.5 |
| 512 | second | 98304 | 49152 | 50176 | 1024 | 48128 | 1024 | 485.5 |
| 1024 | all | 98304 | 49152 | 50176 | 1024 | 48128 | 50176 | 972 |
| 1024 | bypass | 98304 | 49152 | 50176 | 1024 | 48128 | 1024 | 972 |
| 1024 | second | 98304 | 49152 | 50176 | 1024 | 48128 | 1024 | 972 |
| 2048 | all | 98304 | 49152 | 50176 | 1024 | 48128 | 50176 | 1945.5 |
| 2048 | bypass | 50176 | 1024 | 50176 | 1024 | 0 | 1024 | 1024 |
| 2048 | second | 50176 | 1024 | 50176 | 1024 | 0 | 1024 | 1024 |
| 4096 | all | 50176 | 1024 | 50176 | 1024 | 0 | 50176 | 2868.5 |
| 4096 | bypass | 50176 | 1024 | 50176 | 1024 | 0 | 1024 | 1024 |
| 4096 | second | 50176 | 1024 | 50176 | 1024 | 0 | 1024 | 1024 |
| 8192 | all | 50176 | 1024 | 50176 | 1024 | 0 | 50176 | 6762 |
| 8192 | bypass | 50176 | 1024 | 50176 | 1024 | 0 | 1024 | 1024 |
| 8192 | second | 50176 | 1024 | 50176 | 1024 | 0 | 1024 | 1024 |
| 16384 | all | 50176 | 1024 | 25600 | 1024 | 24576 | 25600 | 15573 |
| 16384 | bypass | 50176 | 1024 | 50176 | 1024 | 0 | 1024 | 1024 |
| 16384 | second | 50176 | 1024 | 50176 | 1024 | 0 | 25600 | 15573 |

At 2 GiB RAM the two interleaved streams displaced hot groups before
reuse under immediate admission. Bypass cut source demand from 96 to
49 GiB without any disk. At 4 and 8 GiB, the disk arm wrote 49 GiB
with zero read savings under immediate admission. At 16 GiB RAM the
32 GiB disk retained the full population. Admitting the first pass
cut source demand to 25 GiB. Bypass missed that opportunity and
second-touch wrote the scan too late to benefit the two passes.

This is a deterministic change in reuse distance relative to capacity.
It gives no basis for allocating 16 GiB on a household worker. The
next policy test should separate known one-pass scans from repeating
ranges and charge for misclassification, including data shared across
tenants. No policy is promoted.
