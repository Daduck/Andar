# 7d.8 - Can one missing publication fill the pool?

## Registration

[The failed hour](transaction-seal.md#first-failure) has aggregate counts.
It cannot reveal event order. Test three possible mechanisms separately
on the [same private worker](process-shadow.md#reproduction). Start from
`a2e7045`. This is a finite offline diagnostic, with no live source,
endurance retry or change to [admission](../docs/decisions/0024-endurance-admission.md).

At 20,000 ranges/s and 8.5 pages per range the payload alone is
1,392,640,000 B/s. Writing and reading the mapping require at least
2,785,280,000 logical B/s before source generation and metadata. This
is not a DRAM measurement. With no releases, 512 slots cover 3.012 ms
of average arrivals, or about 6.024 ms if only one of two lanes stalls.
At a nominal 4 GHz each reader has 400,000 cycles per 100 us arrival,
about 5.74 cycles per byte. Compare measured service time and CPU
cycles including waits. Sixteen producers and two readers exceed
the worker's 16 logical processors. No bandwidth or scheduling cause
is assumed.

Keep the existing 2,048-offer timestamp ledger, 4 MiB payload, seeds
1101 through 1105, 50 us absolute gaps and two reader lanes. Use
16 producers for fault controls. At ordinal 1024, separately delay
one producer, all producers or one reader until 8 ms after that
deadline. Preserve the deadlines of all subsequent offers. Report
actual timestamps, lost pages, peak and the number of published pages
still waiting for their first read at the end of the imposed delay.
Count only accepted ranges whose send timestamp precedes the cut and
whose receive timestamp follows it. Never infer the original failure
from a similar count.

Compare strict lane order to visiting ready producer heads in rotation.
Preserve lane, per-producer order, complete byte checks, ownership and
the atomic peak. Primary outcome is fewer missed pages with one delayed
producer in all five pairs, with zero misses for the candidate. Keep
the other two pauses as limits on that conclusion. Test ordinary depth
1 and 16 separately. Require all ordinary candidate pages and retain
timing failures. Check the existing reduced timestamp control separately.
Warm each policy and run two identical strict controls per depth at
seed 900. Alternate the order in each five-pair group, strict first on
odd seeds. Apply the [paired rules](README.md#comparison-protocol)
with 5% tolerance and A/A drift for timing. No timing win with unequal
work. Measure scheduled p99 and achieved page rate. Use the same
short job budgets as [7d.7](transaction-seal.md#fresh-arrivals).
A second diagnostic may refine selection using the same paired design.
Keep measurements separate. Do not change the continuous path or
promote the diagnostic without fresh qualification.

## First control and next hypothesis

At `a42ec0a` rotating eliminated the one-producer misses, but every
simultaneous release still filled the pool. At depth 16 on ordinary
arrivals the median effective rate during reader service was 5.875 GB/s
for rotation. This sums individual reader service intervals, excluding
waiting. A reader must handle about 0.696 GB/s on average. A simultaneous
8 ms gap can leave 160 scheduled arrivals (1,360 pages on average).
Even if all slots are free, readers must release about 848 pages before
all of that work can enter. Speed during the burst matters.

Keep the writer unchanged. Compare the rotating reader with the same
reader checking a page in groups of eight or sixteen words. Test both
against the original word loop. Preserve atomic loads and exact equality
by OR-ing every differing bit, including both header words. Check
deliberate corruption. No sampling or checksum shortcut. Use the same
depths, seed order, budgets, two identical reference controls, warmups,
normal and three pause workloads. Pair each implementation separately
against rotation. Rank by total reader service time for equal verified
bytes at both normal depths. Require inclusive paired Q1 above 5%, A/A
service drift within 5%, no ordinary misses or new single-producer
misses. Keep failed observations. Report scheduled p99, throughput and
the simultaneous-release controls separately. Any qualification claim
still requires the full continuous protocol.

## Confirmation protocol

Both grouped readers at `557b545` had a large apparent service saving.
Neither cleared the 5% service A/A rule at depth 16. Keep that outcome.
Select sixteen words for one independent confirmation because it had
the larger median saving at depth 16 and fewer total misses during
simultaneous release. Remove the eight-word path. Keep both historical
journals at their original revision. No change to the original gates.

At each normal depth warm both, then use twelve fresh two-run A/A
pairs (seed 900) and twelve repetitions of each of the five seed
pairs, alternating order within each seed. Compare the medians of
each group of twelve. Count one paired delta per seed. Also run the
same five pairs per fault at depth 16. Apply the registered service
rule at both depths, reporting all other outcomes including deadline
failures. Only equal verified bytes can establish service savings.
Measure service from the first observed publication through final
acknowledgement per accepted range. Include checks and release. Keep
the original 20 minute job budget. No extension after this series.
