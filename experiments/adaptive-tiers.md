# 6b.1 · Online admission under fixed budgets

## Registration

[6b](tier-study.md#fixed-workload-results) exposed opposite outcomes
for streaming and repeating scans. Test whether a bounded online
history can protect hot traffic without losing all repeat benefits.
No access to future requests, pass counts, generator labels or tenant
popularity. Compare LRU, bypass of declared scans, second touch and
one adaptive rule. LRU admits every request. Bypass skips declared
scans. Second touch requires history for declared scans. The adaptive
rule admits point reads and permits scan fills after observing reuse
of a recent scan group in the same tenant. Expire permission after
a fixed number of consecutive scan misses in history. Do not tune on
validation. Include false declarations and independent hot working sets.

Model 64-page groups, 8 KiB pages. Hold the population fixed at 1 GiB
of point data and a 24 GiB scan. Include a one-pass scan, a repeated
scan, a rotating scan that changes direction or range, and two competing
tenants including a small tenant. Use calibration seed 54 and holdout
seeds 55 to 59. Keep the same offers for every policy. Run nominal RAM
budgets 128, 512, 1024, 2048, 4096, 8192 and 16384 MiB with zero or
twice as much disk. Also fix total capacity at 12 GiB and split RAM
and disk 2/10, 4/8 and 8/4. Deduct payload metadata, history and
scratch. Bound state per tenant. Count reads per tenant, repeated
copies, evictions, writes, write amplification and classification
mistakes. Verify tiny traces independently. Cap each invocation at
15 minutes. Keep two deterministic replays. No OS or device claim.

Use two source-cost sensitivities, 1 and 4 units per source MiB.
Charge one unit per cache MiB read or written. These model relative
costs only. To consider a policy change require at least 5% lower
median cost against the best fixed strategy over the full fixed mix,
no higher hot-tenant source traffic, and no workload more than 5%
worse than that strategy at either price. Report failures and regret
against each workload's best fixed arm. This cannot promote a policy.

Register physical workload, minimum free memory, file limits, maximum
logical writes per SSD and deadlines separately before file runs.
Use a local synthetic immutable source larger than cache capacity.
Separate application calls from OS residency and device traffic.
Do not reset host caches or allocate modeled budgets under pressure.

## Frozen rules

Use a shared LRU per tier. A RAM miss consults disk, even on bypass.
An admitted source miss fills both. A disk hit can refill RAM. Count
LRU replacements at each level, final copies at both levels and
point misses individually for each tenant. Include trailing unused
fills and bypasses followed by a later request as diagnostics.
Only the scorer knows the true class and remaining request count.
Serial requests have zero overlapping followers. Do not extrapolate
the savings from concurrent duplicate suppression to this model.

Reserve two history entries per RAM group at 64 bytes each, divided
equally by configured tenant count. Observe declared scans including
hits. A repeat permits the current request and the next seven history
misses for that tenant. Point declarations leave this counter alone.
Charge every arm 224 bytes per RAM page, 96 per disk page and 1 MiB
scratch including fixed state. The trace and scorer are external.

Each round alternates points and scans. Permute the point cycle
and offset the scan with the seed. Repeat uses the same order twice.
Rotation reverses the second pass and then revisits the first half.
In competition every eighth point belongs to a second tenant with
1/16 of the point population. The main tenant scans twice. Flip
every 31st declaration, offset by seed. The mixed fixed comparator
minimizes summed cost over the four equally represented traces and
five holdouts separately at each split and price. Score paired
median savings over the five summed workloads. Veto on any trace
and seed with more than 5% cost regression or increased point
source traffic for either tenant. Keep calibration separate.

## Run the model

Use a fresh private output directory and a supervised host. Compare
the two journals byte for byte before interpreting the scored mix.

```sh
cargo build --offline --locked --release --example adaptive
target/release/examples/adaptive --tiny > runs/tiny.csv
python -m lab.adaptive runs/tiny.csv --tiny
target/release/examples/adaptive > runs/a.csv
target/release/examples/adaptive > runs/b.csv
cmp runs/a.csv runs/b.csv
python -m lab.adaptive runs/a.csv > runs/model.json
```

All traffic counters are groups. Amplification divides logical cache
writes by source reads. Copies count final overlap. Evictions are
charged to the fill that triggered replacement. Cost excludes RAM
hits and charges local file reads and writes.
