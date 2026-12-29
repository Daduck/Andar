# Trace v1

All integers are little endian. Start with ASCII ANDTRC01, then seven u32
fields (generator 1, SplitMix64 ID 1, 8192 bytes, total pages, hot pages,
measured point count, case ID) and the u64 seed. Each record has four u32
fields (zero-based sequence, dataset, relation, block). The separate oracle
stores one u64 per record, packing dataset:16, relation:16 and block:32.
The evaluator regenerates both before replay. Policies see only current keys.

For small, partition 65,536 pages equally between A (1) and B (2), relation 1.
Draw 120,000 A requests with replacement. Use unbiased rejection then modulo
10 and draw uniformly from the first 2,048 pages for 0–8 and the remainder
for 9. The first 20,000 warm the 4,096-slot cache. During measured A requests
25,001–75,000 insert floor(i × 32,768 / 50,000) cumulative sequential B reads
after the ith request in this interval. Case IDs in order from zero:

* alone omits B without changing A
* mixed follows this schedule
* shift moves the hot interval forward by its width after the scan
* uniform samples all of A uniformly without B
* scan reads all of B once from empty

Tiny uses halves of 256 pages, 16 hot, 32 slots and 1,000 measured points
with the same proportions. Seed 42 starts with 13679457532755275413.
Small mixed must yield 100,000 A plus 32,768 B measured accesses.

The [order study](../experiments/order-results.md) replays original,
dispatched and observed lookups for the v1 mixed workload, then replays
interleaved publications at identical capacity. The trace format is unchanged.

## Policy controls in trace v2

The [policy study](../experiments/policy-study.md) uses ANDTRC02, generator
2 and the same field widths, byte order, point counts and identity oracle
as v1. The input digest binds trace followed by oracle. Preserve the v1
generator, case numbering and golden outputs. Neither generator supplies
future keys, scan labels or answers to the policy.

| ID | Name | Change from mixed |
|---|---|---|
| 0 | mixed | Same requests as v1 mixed |
| 1–3 | order-4, order-16, order-64 | Fisher–Yates within aligned B groups of the named width |
| 4 | shuffle | One permutation over all B blocks |
| 5 | repeat | Cycle through the first half of the nominal cache page count in B |
| 6 | alternate | Alternate that range with one beginning halfway through B |
| 7 | shift-during | Rotate A block numbers by the hot width halfway through measured A |
| 8 | shift-after | Use the v1 shift distribution immediately after the scan |
| 9 | recurring | Replace every eighth B request starting at zero with a cyclic key from a hot range one eighth the A hot width |
| 10 | uniform | The v1 uniform A stream without B |
| 11 | alone | The v1 mixed A stream without B |
| 12 | order-32 | Shuffle B within consecutive groups of 32 for the E4 confirmation |

IDs 0–11 remain the original development set. The [local search](../experiments/local-search.md)
also reverses consecutive groups of 16 requests within each warm and
measured phase of mixed during simulation. This replay never changes the
trace format. ID 12 stays out of E4 selection. E5 treats it as a development control.

The permutation RNG is SplitMix64 seeded with the trial seed XOR
`0x52324f5244455202`. Draw separately from A, swapping each descending
position with an unbiased position between zero and itself inclusive.
The repeated range is 2,048 pages on small at **both** byte budgets.
Changing the cache leaves the workload unchanged. Cold groups preserve
the multiset of scan keys. Reuse controls deliberately change it.

## Bounded reuse study

The [4d experiment](../experiments/reuse-study.md) appends schedule IDs
to the study format. Keep the synthetic small profile and A ordering.
Each added schedule contains exactly 32,768 measured B requests.
A partial final pass stops at the common request count.

| ID | Schedule | B sequence |
|---|---|---|
| 13–18 | range-N | Cycle through 1,536, 2,016, 2,047, 2,049, 2,176 or 3,072 pages |
| 19–21 | below, at, above | Cycle through floor(0.75, 1 or 1.25 times LRU slots) at the current cap |
| 22 | twice | Repeat the first 2,048 pages once, then resume cold reads at offset 4,096 |
| 23–24 | gap-short, gap-long | Insert 256 or 8,192 distinct B reads before that second pass |
| 25 | overlap | Alternate two 2,048-page ranges with 1,024 pages in common |
| 26 | interleaved | Alternate individual requests into two disjoint 1,024-page cycles |
| 27 | partial | Cycle over 2,048 pages and shuffle every other 16-page group |
| 28 | return-jitter | Cycle across three 2,048-page ranges offset by 512 pages and shuffle within eights |

Use IDs 0–27 plus the separate reverse-16 replay in simulation.
Reserve ID 28 for the independently frozen checks. Unlike the original
fixed repeat, the relative cases scale with the control's capacity at
16, 24 and 32 MiB. Keep that range fixed across policies even when a
larger tag table reduces usable slots. File comparisons use only 32 MiB.
A gap counts B requests. It adds no artificial wall-clock sleep.

## Object model workloads

The [5b protocol](../experiments/object-study.md) fixes the generator,
prices, service windows and resource limits for these two questions.
The [results](../experiments/object-results.md) retain sparse percentiles
and censored recovery. Future longer windows require a new registration.

### Many databases

Start with 10 synthetic databases and scale to 100 and 1,000. Include a
small high-frequency tenant, a few busy tenants and many mostly idle ones.
Run identical foreground requests with and without a competing report.
Rotate the busy tenants and the scan owner. Include a small database that
wakes after a long idle period. Record the distribution and resource budget.

Report per-database completions, sample counts, p99, throughput, misses,
rereads and recovery after the scan. Show the largest relative regression
and the smallest active database alongside totals. Mark sparse percentiles
inconclusive. Extend the run within budget if needed. No aggregate gain can
hide a starved database.

### Local object storage model

Run deterministic latency profiles of 5, 10, 25, 50 and 100 ms before
introducing a real service. Vary one factor at a time, including bandwidth,
concurrency, cache size, retries and fault rate. Compare 8 KiB point reads
with grouped ranges of 32, 128, 512 and 1,024 KiB. Count useful bytes,
transferred bytes, GETs, retries, request wait and verification failures.
Use a seeded virtual clock for the first sweep. Separate modeled time from
wall time measured against a local fault-injecting server.

Include delayed, truncated, corrupt, missing and stale responses. Specify
a versioned price model and ceilings on requests, bytes and cost. Compare
cost per completed workload and per useful byte. This experiment needs no
account, new snapshot format or real object store.
