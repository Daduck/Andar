# E6 and 4f | protecting lookups during sustained experiments

Preregistered against [4e](physical-results.md) at 31d9ecc, before
measurement. Follow the [comparison protocol](README.md#comparison-protocol)
and [worker decision](../docs/decisions/0011-sustained.md). One bounded
round precedes a decision on the [5a control](../bench/postgres/README.md#planned-pressure-control).
No automatic promotion. Negative or unresolved results can close a study.

## Mechanisms and selection

On repeat, second-4096-8 saved 28,831 B reads against Q2 at a cost of
4,125 extra A reads at depth one. At depth 16 the A p99 loss against Q2
reproduced on two fresh machines' local controls. More B reuse may displace
hot pages. It can also change the work waiting behind each lookup. Test
one change to second-touch admission at a time on the unchanged reader.

- Shield. On a hit give a resident page one more chance before replacement.
  Bound the number of skipped victims per insertion to 1, 2, 4 or 8.
- Pace. Reduce admission during sequential miss runs and reopen immediately
  on discontinuity. Detect adjacent blocks from past misses by relation,
  with thresholds of 2, 4, 8 or 16. Test the cost in lost reuse.
- Weigh. Compare recent incoming miss evidence with the eviction cost
  suggested by a reused victim. Admit against a hot victim only after
  2, 3, 4 or 5 touches. No stream labels or future information.

Use 4,096 history entries, one-in-eight exploration and equal charged
budgets. First reproduce the A/B accounting for LRU, CLOCK, Q2, direct
and second at 16, 24 and 32 MiB. Screen the full 4e transition grid on
seeds 810101, 810103 and 810107. Repeat each prediction twice. Within
each seed compare six distinct proposals per arm. Rotate arm order.
Fixed visits the first and third parameter of each family. Random draws
without replacement. Adaptive visits each midpoint (index 2) then
prioritizes neighbors in the best family, keeping the other arms private.
Use equal evaluation counts and time ceilings. Report matched cost,
coverage, best changes and stalls. Rank by count of byte losses over
5% against the better LRU/CLOCK serial total, worst change, mean change,
then name. Always freeze one representative per family using the best
mean rank over all three seeds among settings evaluated on all three.
Keep the development evidence and isolate the confirmation inputs.

## Complementary simulation check

After freezing the three finalists, assign distinct settings within every
family on historical 4e development seed 710061. Windows runs indices
0 and 2, macOS 1 and 3 in ascending parameter order. Each host repeats every 66-cell grid twice
and checks all five controls locally. Compare logical control digests
excluding ABI-dependent layout bytes after validating local budgets.
Charge at most 300 seconds per host against the screening allowance.
This is sensitivity evidence only. Keep the original ranking, holdouts
and file panels frozen. The locked binary rejected the initially planned
860031 transition screen before producing a grid. Use the existing
development input to test parameter settings absent from 4e without
changing the worker release. Count this as reused input. The later
rolling probes divide fresh file inputs by availability, independently
of this static parameter partition.

## Native file panels

Use one locked native release per host, small synthetic buffered files,
32 MiB, fresh readers, depth 1 and 16 primary and 4 diagnostic on mixed.
Use independent local controls and at least five complete alternating
pairs per comparison. Apply the same signed medians, inclusive quartiles,
A/A bands and incompleteness gates as 4e. Verify exact serial reads.
Keep CPU, RSS, scan time, throughput, A and B reads, hits and p99.
Never pool raw timing across hosts. No device or SQL inference.

Both computers run all 12 primary workloads from 4e on 820001, including
2,049, 2,112 and 2,176 pages. Run the three candidates and second against
a local LRU/CLOCK calibration (three pairs, five A/A pairs) and include
direct and Q2 on mixed. On repeat test the candidates against fixed LRU
and Q2 as well. Use four epochs per member. For mixed and repeat compare
shared calibration and A/A with dedicated full controls per candidate
on the same input and depth. Report saved control time and changes to
reference, bands, metric classes and verdicts. Any disagreement prevents
adopting the cheaper procedure for qualification. Always use dedicated
controls for the independent checks on 830011 mixed, 830017 repeat and
830023 alone. Reserve them until both primary panels are verified.
Retire every observed input. No tuning on file results.

A qualifying candidate needs complete correct work, no scan above 10 s,
at least 20% mixed file byte savings against the local calibrated control,
at least 10% repeat savings against LRU and at most 5% other primary
byte loss. Require no more than 5% loss in A rate and p99 versus each
applicable reference including Q2 on repeat. Require resolved comparisons
on both hosts including A alone at depth 16 and fresh confirmations.
Retain resolved gains below target. No default changes.

## Throughput and availability

Before the long window use five blocks of two distinct small mixed
buffered campaigns (840000–840009) per mode. Depth 16, one epoch,
one common fixed family representative against calibrated LRU/CLOCK.
Alternate modes. In solo mode Windows takes both. In dual mode one goes
to each host. Require overlap in dual only. Report elapsed time between
first grant and last acceptance, worker cost, exclusions, paired rates
and inclusive quartiles. Count the repeated inputs only once for coverage.

Start a separate six-hour window after the blocks. Require both physical
hosts to keep contacting the coordinator, with no gaps beyond the lease
TTL. Include primary and confirmation work. Fill available slots with
distinct mixed, repeat, A-alone and transition probes in rotating order
from 850000 upward using 16 epochs. Distribute by compatible pull. Limit
new probes to the first six hours, drain outstanding work and keep
unused definitions out of coverage. Finish mandatory work even if it
extends past six hours. No throughput extrapolation from short blocks.
Record successful unique campaigns per wall hour, independent repeats,
useful worker time, control overhead, idle gaps, failures and stalled
progress. Test outages and recovery separately from qualified uptime.

## Per physical computer

- 86,400 occupied seconds, 1,468,800 lane seconds, 2,048 MiB benchmark
  RSS, 16 GiB new experiment artifacts and one occupied slot. Windows
  and WSL2 share it. No overlap with builds or independent checks.
- Allow 3,600 seconds for screening (300 per arm and seed plus controls),
  10,800 for preparation, verification and recovery and at most 72,000
  seconds of pool work per group including lost reservations. Stop at
  limits, invalid answers, unsafe conditions or missing essential controls.
  No budget refill on restart. Check free disk before starting.
- Start from planning shares of 35% exploration, 25% replication,
  30% calibration and 10% recovery. Since 4e spent 62.5% of file time
  on controls, reserve room for full calibration in every campaign,
  debit measured costs and reduce exploratory volume first.
- Keep generated page fixtures disposable. Retain checksums, parameters,
  raw observations, private journals and receipts. No changes to existing
  runs, public hosting, CI, startup, power settings or firewall rules.
