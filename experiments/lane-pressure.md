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

## Results

All three journals were verified on the timing worker, the controller
and ARM64. The latter two replayed the same recorded inputs. The timing
results apply only to the Windows worker. These are finite queue tests.
No changes to the continuous driver policy, resource budget or live
eligibility follow from them.

### Isolation

In 78 cells at `a42ec0a`, pausing producer zero caused the strict
reader to wait for ordinal 1024 while later work held 510 to 512
pages on its lane at the 8 ms cut. All five runs reached capacity.
The rotating reader completed 69 to 70 later requests on that lane
before the cut in each trial and left zero such pages waiting. Send
time is taken just before publication and receive time just after
acquisition. This interval includes handoff, so counts show completed
copies waiting to be observed. They do not prove an exact instant of
publication. A blocked reader cannot use this bypass.

| Pause | Strict missed pages by seed | Rotating missed pages by seed |
|---|---|---|
| One producer | 231, 260, 245, 238, 291 | 0, 0, 0, 0, 0 |
| All producers | 653, 818, 818, 721, 733 | 640, 755, 618, 575, 767 |
| One reader | 334, 341, 332, 321, 318 | 363, 353, 341, 331, 313 |

No normal misses. Median paired scheduled p99 improvements were -1.01%
at one producer and +1.49% at 16. A/A drift was +13.20% and +0.03%.
Removing the reservation timestamp changed median paired p99 by -0.20%
and +0.99%. Neither comparison establishes a timing gain. Across the
five all-producer pauses every refusal started after the release,
unlike the strict single-producer pause where 100 started before it.
Two different mechanisms therefore reproduce saturation. Neither
identifies the cause of the historical hour failure.

### Full-page comparison

The 116-cell screen at `557b545` gave median service savings of 69.71%
and 70.16% for eight words at depths 1 and 16. The corresponding
sixteen-word savings were 67.45% and 70.74%. Depth 16 A/A service
drift was -11.86% and +13.22%, respectively. Keep the screen inconclusive.

The 322-cell confirmation at `1d43eb3` passed the predeclared service
test with no missed pages or deadline failures in the 288 A/A and
normal observations. The same 142,606,336 bytes per trial were checked.
A separate release test flips a bit in each of the 1,024 words in turn,
including the header and remainder. Atomic loads, ownership and every
comparison remain mandatory.

| Depth | Reader ms, rotation / grouped | A/A | Paired improvement by seed (%) | Q1 / median / Q3 (%) |
|---:|---:|---:|---|---|
| 1 | 22.825 / 7.680 | +2.97% | 66.26, 68.51, 66.24, 62.50, 66.77 | 66.24 / 66.26 / 66.77 |
| 16 | 28.738 / 8.346 | -1.94% | 70.93, 70.52, 71.17, 71.11, 70.62 | 70.62 / 70.93 / 71.11 |

At depth 16 this is 4.96 to 17.09 GB/s of payload per reader service
second, or about 0.234 nominal cycles per byte at 4 GHz. Real reader
thread cycles per byte including waits were 6.36 in both cases. Faster
verification leaves more time waiting for arrivals. The fixed offered
rate does not establish a maximum sustainable rate or a DRAM ceiling.

| Depth | Metric | Rotation / grouped | A/A (%) | Paired improvement by seed (%) | Q1 / median / Q3 (%) |
|---:|---|---:|---:|---|---|
| 1 | Scheduled p99 us | 50.3 / 36.4 | -6.41 | 30.23, 26.54, 35.98, 20.78, 27.16 | 26.54 / 27.16 / 30.23 |
| 16 | Scheduled p99 us | 349.75 / 327.75 | +0.35 | 9.12, 3.89, 9.24, 5.48, 6.29 | 5.48 / 6.29 / 9.12 |
| 1 | Pages/s | 170045 / 170049 | +0.001 | 0.008, -0.004, 0.003, 0.001, 0.002 | 0.001 / 0.002 / 0.003 |
| 16 | Pages/s | 169880 / 169860 | -0.036 | -0.068, 0.111, -0.038, -0.015, 0.003 | -0.038 / -0.015 / 0.003 |

Depth 1 scheduled latency is inconclusive due to A/A drift. Depth 16
scheduled p99 improved. Throughput did not materially change. With
rotation in both arms the single-producer fault again lost zero pages.
Simultaneous-release misses totaled 3,752 versus 1,779. Single-reader
misses totaled 1,635 versus 1,723. The latter two comparisons cover
unequal work. Keep both failures. Faster comparisons cannot release
a page assigned to a parked reader.

Keep the rotating and grouped variants in the finite harness. Before
any continuous port, prove exclusive claims and exactly-once retirement
when a second reader can help. Measure bursts separately and preserve
the [admission decision](../docs/decisions/0024-endurance-admission.md).

## Reproduction

Use an isolated clean checkout with the machine lock and household
monitor. Build the locked release example and run the corruption test.
Capture only on the approved timing worker. Each capture requires a
fresh private path. Review copies on the controller and ARM64 without
capture. The original eight-word screen is available only at `557b545`
using `--groups`. The current reviewer also checks the confirmation.

```sh
cargo build --locked --release --example page_queue
cargo test --locked --release --example page_queue
python -m lab.lane_pressure runs/lanes.gz --capture
python -m lab.lane_pressure runs/lanes.gz
python -m lab.lane_pressure runs/confirm.gz --confirm --capture
python -m lab.lane_pressure runs/confirm.gz --confirm --decision
```
