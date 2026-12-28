# E7 and 4g | scaling and implementation cost

Preregistered from [E6](sustained-results.md) at 04b2ef6.
Apply the [paired rules](README.md#comparison-protocol) and
[worker decision](../docs/decisions/0012-scale-and-language.md).
Only synthetic inputs. Preserve losses, unsupported configurations,
invalid runs and inconclusive outcomes.

The original design follows. See the [E7 findings](scale-results.md)
and [4g findings](blood/results.md) for outcomes and limitations.

## E7

Does a third independent worker add useful throughput after coordination,
control and idle costs? Fix the measured code, native optimized build,
workloads and evaluator. One group per physical machine including any
guests. The solo arm uses Windows, dual adds macOS ARM64, triple adds
a second Windows x86-64 machine. Mask host identifiers in public reports.
The measurement process runs independently of any coding assistant.

First rehearse a completed but undelivered tiny Rust simulation (seed
910001). Stop the original worker and restart the private coordinator.
Let the lease expire and verify one acceptance on another physical
machine before the original returns. Retain the late outbox and the full
lost reservation. This diagnostic contributes no production work.

Use all six permutations of solo, dual and triple in lexicographic
numeric order. Each mode processes six identical mixed inputs in a block,
seeds 911000–911035, with new readers, depth 16 and one epoch. Use the
E6 short panel (shield-4, three LRU/CLOCK selections, five A/A and five
comparison pairs). Assign equal integer counts per eligible worker.
Require real overlap. Report verified rate changes per block from first
grant to last acceptance with inclusive IQR, aggregate rates, worker cost
and marginal changes. Use both signed changes and the raw counts.

Then run triple, dual and solo for six hours apiece, draining between
arms. This order releases remote workers early and can confound long-run
changes with time of day. Report the short balanced blocks separately.
Use the same ordered stream of up to 160 inputs in each arm, starting at
912000. Cycle mixed, repeat, alone and the 2,049, 2,112 and 2,176 page
transitions. Use the E6 56-pair, 16-epoch probe at D1 and D16. Dispatch
to the next available compatible worker. No speculative duplicates.
Use cumulative observed completion cost to report throughput and stalled
periods. Admit no new work after cutoff. Count complete receipts by
cutoff and report the drain separately. Compare the same completed
prefix as a sensitivity check. Reusing an input across arms adds no
new coverage. Preserve every individual result and track first and
subsequent resolved gains within fixed local comparisons.

A qualifying triple window requires three distinct physical workers with
no contact gap over 120 seconds or empty queue without active work for
that long. Report each worker's idle gaps. Stop on invalid work or
unrecoverable loss. No software restart resets a lease, clock or budget.
Prioritize the triple window if the measured cost exceeds estimates.
Record shortened controls and do not infer missing six-hour ratios.

## 4g

Hypothesis: with the same algorithm and requested bytes, Blood can
reduce execution cost without increasing memory or losing correctness.
Pin the official [v0.0.25 release](blood/README.md). Record target, compiler identity and
flags. Test feasibility on disposable local paths. Never use Blood
for the server, transport or credential handling.

Before timing, compare a direct implementation with Rust on hand-checked
traces, a seeded differential corpus and every 4f primary workload.
Use LRU, CLOCK, Q2, second-4096-8 and weigh-3. Include the uncached path
for files. Check each serial decision, A/B attribution, victims, reads,
hits, checksum and error behavior. Compare identical effective slots
first, then charge complete 16, 24 and 32 MiB simulation budgets. Reveal
capacity differences separately. Equal answers remain mandatory at all
depths. Parallel order can change victims. Preserve the observed order
when replay is possible.

Qualify a file reader only after serial parity. Pin weigh-3 as the
primary policy. Include the other policies as controls. Use the existing
8 KiB immutable format, warmup and closed-loop request streams. Compare
fresh Rust and Blood readers locally on identical 32 MiB budgets,
primary D1 and D16, diagnostic D4. Use new development seed 921011,
reserved confirmation seed 931021, diagnostic seed 42. Do not feed
confirmation data back into selection. Freeze implementation details
and resource accounting before using these inputs.

Measure throughput, A p50/p95/p99, B p99 and scan completion within
10 seconds, CPU, peak RSS, hits, file traffic and metadata. Measure build
time and compiler memory separately. Distinguish application reads,
OS-cache service, process RSS and physical I/O. Use dedicated local
A/A controls for each implementation, five pairs per control and at
least five alternating implementation pairs. Use the larger local
noise band per metric. Preserve unrounded medians, inclusive quartiles,
order, uncertainty and failures. Separate instrumentation cost. Examine
copies, allocation, synchronization and layout before attributing a
change to the language. Test transferable changes separately in Rust.

Require correct answers, resolved gains of at least 10% in throughput
and A p99 on mixed and repeat at both primary depths on at least two
physical hosts, no loss above 5% on other primary controls and no higher
comparable measured memory. An inconclusive or unsupported cell cannot
authorize replacement. Document maintainability and reproducibility.
A negative feasibility result can close this investigation with a
minimal reproducer and explicit missing evidence.

## Physical ceilings

Allow 86,400 active seconds, one timed process, 2,048 MiB benchmark RSS
and 16 GiB new artifacts per physical computer. Check disk before start.
Allocate 73,500 seconds and 11,520 MiB per physical pool group including
losses, 5,700 seconds to preparation, validation and recovery outside
the pool, and 7,200 seconds to language experiments. Preserve a combined
4,864 MiB outside the pool including tools. Release unused time to 4g
only after recording real consumption. Reserve calibration within every
panel. E6 consumed 33.90% of worker time on controls and sharing changed
six of 24 decisions. Avoid concurrent builds or independent checks on
a timed host. No permanent network, power or startup changes.
