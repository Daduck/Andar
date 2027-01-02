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
