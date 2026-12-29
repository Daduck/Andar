# 5b | Cheap reports can still delay a busy database

**Decision.** Keep Rust and the current reader. Test physical I/O in 5c.
Do not promote a scheduler, introduce a format or authorize remote storage.
The [model](object-study.md) makes grouped reads worth investigating for
dense reports. It does not show service parity. See the [paired matrix](object-matrix.md)
and [decision](../docs/decisions/0014-object-model.md).

## Evidence

Run at `86365f51d6b6c3132244439576968a9180fa9215` after registration at
`ae9852c`. One local process finished 24 profiles × five seeds, 630 arm
runs plus 24 pairs of A/A simulations. Recorded member time summed to
101.69 s and the journal occupied 661,154 bytes. These are execution
budgets. All service times below use the virtual clock.

Two complete replays matched every stored row and produced identical
summary exports. Their SHA-256 was
`4d7ff0e693a4b0e17740b0cf9bef962fe9b7d0e4fad233be8bae9e4ce95993a9`.
A new run has new receipt times and a different journal hash. Compare
the uncompressed seed observations across runs. Two additional billing
replays at `e7e8835` matched all frozen service counters and each other.
They attributed each attempt and byte to its database, including failed
attempts, and reconciled 103,500 database rows. This attribution was added
after collection. It changes no offer, receipt or selection criterion.

## Dense reports

At 100 databases, 16 lanes and 16 MiB of modeled cache, each trace
offers 43,000 lookups plus 4,096 report pages when enabled. The table
shows medians. Cost covers the full trace. Service covers the exposure.

| Arm | GETs | Wire KiB | Units | Units/useful MiB | Lookup p99 ms | Lookups/s | Report s |
|---|---:|---:|---:|---:|---:|---:|---:|
| No report | 7,529 | 60,232 | 8,131,320 | 138,240 | 25.173 | 999.875 | — |
| Point | 12,729 | 101,832 | 13,747,320 | 138,240 | 1,527.786 | 956.875 | 9.390 |
| Range | 9,035 | 103,000 | 10,065,000 | 100,064 | 32.297 | 999.500 | 7.791 |
| Bypass | 7,785 | 93,000 | 8,715,000 | 95,959 | 25.173 | 999.875 | 7.791 |
| Prefer | 7,785 | 93,000 | 8,715,000 | 95,959 | 25.173 | 999.875 | 7.791 |

* **H1.** At 128 KiB with ordinary admission the median paired cost
  fell 26.79% versus point. Wire bytes increased 1.18%. Even 1,024 KiB
  reduced cost by only 28.40% in this case.
* **H2.** Bypassing admission for the report brought the cost reduction
  to 36.61% and the byte reduction to 8.67%. The latter misses the
  separate 20% target. Repeated reports instead transferred 20.20%
  more than point with bypass. Admission can preserve useful reuse.
* **H3.** Adding priority to bypass had the same displayed dense medians.
  Do not attribute the combined benefit to scheduling. Against point,
  prefer saved 36.75, 36.37, 36.80, 36.38 and 36.61% by seed, IQR
  36.38–36.75%. Repricing at 100 and 10,000 units per GET yielded
  25.43% and 38.60% median savings. The result changes with the workload.

## Service and coverage

With prefer, the worst eligible paired p99 improved 97.77% against
point yet **regressed 38.75% against no report** (median across seeds).
Aggregate p99 was unchanged against no report. For seed 51001 the same
DB 3 had the worst eligible p99 change under both comparisons. Its bill
and rate matched no report while its p99 rose from 25.173 to 34.928 ms.

| Seed 51001 | Units | Samples | p99 ms | Rate/s | Misses | Recovery s |
|---|---:|---:|---:|---:|---:|---|
| DB 3 point | 2,066,040 | 800 | 1,562.799 | 89.625 | 520 | 1 |
| DB 3 prefer | 1,705,320 | 800 | 34.928 | 100.125 | 258 | 0 |
| Tiny DB 0 point | 1,878,120 | 3,400 | 1,403.176 | 418.750 | 321 | 1 |
| Tiny DB 0 prefer | 1,854,360 | 3,400 | 25.173 | 425.000 | 306 | 0 |
| Sleeper DB 4 point | 157,680 | 200 | 1,437.631 | 24.250 | 76 | Sparse |
| Sleeper DB 4 prefer | 157,680 | 200 | 25.173 | 25.000 | 38 | Sparse |

Aggregate recovery started immediately for prefer and after one second
for point in all five pairs. Zero denotes the start of three qualifying
seconds. It cannot certify recovery for the sleeper. At 10, 100 and
1,000 databases with 16 lanes, prefer saved 43.3%, 36.6% and 28.5%
against point. Respectively 5, 95 and 800 exposed databases lacked full
comparison coverage per seed. With 1,000 databases another 195 had no
exposure arrivals. Longer observations for quiet databases need a new
protocol. The fixed eight-second exposure cannot support their p99.

## Counterexamples and failure costs

* Sparse reports with prefer transferred 216.58% more and saved just
  6.88% at the central price. With cheap GETs cost rose 82.51%. Priority
  lowered aggregate p99 from 134.785 ms with bypass to 35.821 ms,
  while the byte penalty remained. Ordinary 32 KiB ranges lost 7.09%
  on cost and 14.29% on worst rate against point.
* One lane at 100 databases yielded a 58.47 s median prefer report,
  well over 12 s. Worst relative rate fell 100% in the median pair.
  Recovery was censored. Do not equate draining the queue with meeting
  service constraints. At 100 ms latency even 16 lanes missed the limit.
* With prefer the modeled cost change versus point ranged from a 0.9%
  loss at zero cache to savings of 24.6%, 36.6% and 43.7% at 8, 16
  and 32 MiB. The workload and transfer reserve stayed fixed. These
  comparisons do not predict the value of 16 GiB on a physical host.
* **H4.** All five failure modes occurred. At 5% faults, zero, one and
  two retries gave median prefer failed-page counts of 536, 19 and 0,
  with median attempts retried of 0, 385 and 407. Only 0, 0 and 3 of
  five traces completed respectively. Two retries still lost a lookup
  on seeds 51001 and 51005. Even 1% faults and one retry completed
  only three traces. Failed traces count toward resource use. Their
  apparent cost differences cannot qualify as savings.

Every comparison retains at least one exclusion. Hitting a modeled price
target alone cannot establish equal service, correctness on actual
responses, durability or a need for a remote client.

## Reproduce

Use a clean checkout containing the billing tool, one local foreground
slot and fresh ignored paths. The original matrix commit also supports
run, verify and export. Use the same checkout to resume a journal.

```sh
python -m lab.objects run runs/objects
python -m lab.objects status runs/objects
python -m lab.objects verify runs/objects
python -m lab.objects export runs/objects
python -m lab.object_bills runs/objects runs/review
```

Use `rest` and `wake` in place of `status` for a pause between members,
then resume with `run`. A start without a receipt blocks reuse of that
member. Preserve the interrupted journal and use a new root. Verify and
export recompute recorded rows. The billing directory contains private
`databases.csv` and the `5b.json` [dashboard projection](../docs/progress-website.md#research-dashboard).
