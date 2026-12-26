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
