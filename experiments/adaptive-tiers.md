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

## Simulation result

Two ARM64 runs of `d6e3223` produced identical CSV (SHA-256
`b0132a7faaa3a366a430557166a6da1cbd828ca3a0ce14e04d6e22449168b2af`).
The controller reproduced the scores and both machines matched the
192 tiny combinations. The 4/8 split occurs in both schedules. Its
two copies agreed. Check that equality and score the split just once.
This leaves 1,536 distinct rows including calibration and **zero of
32** distinct split and price comparisons passing.

At a fixed total of 12 GiB bypass minimized mixed cost at both prices.
Positive would favor adaptive. Worst loss is over individual holdouts.

| RAM / disk GiB | Median at 1 | Median at 4 | Worst loss at 4 |
|---|---:|---:|---:|
| 2 / 10 | -6.57% | -1.72% | 5.56% |
| 4 / 8 | -7.66% | -2.09% | 6.55% |
| 8 / 4 | -13.82% | -4.05% | 12.51% |

At 16/32 GiB with source price 4, LRU won. Adaptive cost 31.62%
more at the median. On the repeated trace at seed 55, LRU sourced
25,600 MiB. Adaptive sourced 49,416 MiB, the same as bypass, but
wrote 25,600 MiB against 2,609.5 MiB for bypass. Admission on a
last pass can pay almost the full write cost without a future hit.
Misdeclared points also cost 33 MiB of extra source reads in this
example. These results reject this permission rule for the fixed
mix. They do not establish device costs or a universal winner.

## Why the rule failed

Run `python -m lab.adaptive --losses samples.csv` on either original
full CSV. Keep each mixed reference fixed across its four workloads.
Bypass won 21 of the 32 split and price combinations and LRU won 11.
All 32 missed the median target. Twenty exceeded the maximum allowed
loss and 13 increased point misses for some tenant. These counts
overlap. The two price sensitivities reuse the same requests.

| Workload | Higher total cost | Any loss over 5% | More source reads | More terminal fills |
|---|---:|---:|---:|---:|
| Single pass | 6 | 0 | 7 | 0 |
| Repeated | 2 | 2 | 1 | 1 |
| Rotation | 32 | 20 | 27 | 26 |
| Competition | 3 | 1 | 1 | 4 |

Each column except the limit aggregates the five holdout seeds
before counting comparisons. Rotation alone trips the loss limit in
all 20 affected comparisons. Short-term group reuse cannot ensure
another use after a change of direction. More terminal fills in 26
comparisons and more writes in 17 support this explanation. These
aggregates cannot attribute every lost point hit to a specific fill.
Keep existing defaults. Test reducing speculative fills on rotation
with fresh seeds before considering another admission rule.

## Rotation diagnostic registration

Hypothesis: removing permission for seven subsequent history misses
cuts terminal fills and cost on rotating scans. Compare the existing
Second rule (exact history hit only) against Adaptive (hit plus seven)
under the same 16 unique splits, four workloads and two prices.
Preserve the LRU and Bypass controls. Use new seed 60 for development
and 61 through 65 for diagnosis. No reselection of the reference,
change to the original acceptance checks or default policy.

Retain the original group sizes, metadata charges and 15-minute
invocation bound. Compare both machines' CSV and a new tiny oracle.
Require exact counts and identical offers. For each split and price,
report the median relative rotation gain, total terminal fill change,
any point regression per tenant and any workload loss over 5%.
Count support only with fewer terminal fills and positive median
rotation savings. This is diagnostic only. Seeds vary permutations
and errors but preserve workload structure. Defer to SQL verification
if capacity becomes constrained.

## Rotation diagnostic result

At `7917b23` the two hosts agreed byte for byte on both CSV files and
both scores, including 192 independent tiny checks. The full CSV
SHA-256 was `f241b934b886a43bca709576daf22472cb246025c11a58b29b5cf9708dc38929`.

```sh
cargo build --offline --locked --release --example adaptive
target/release/examples/adaptive --rotation --tiny > tiny.csv
python -m lab.adaptive --rotation --tiny tiny.csv
target/release/examples/adaptive --rotation > rotation.csv
python -m lab.adaptive --rotation rotation.csv
```

Second reduced terminal fills in 14 of 16 splits. At 16 GiB RAM
terminal fills instead increased with and without disk. Only 15 of
32 split and price combinations both reduced terminal fills and
improved median rotation cost. Median changes ranged from -0.63% to
+2.37%. Four comparisons increased point misses for some tenant.
None exceeded 5% loss on a single workload against Adaptive. Adaptive
itself failed the original fixed reference. Reducing speculative fills
alone does not close that gap. Keep both rules experimental.
