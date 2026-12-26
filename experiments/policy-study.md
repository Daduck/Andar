# 4b · Policy study protocol

**Predeclared before evaluation.** At depth 16 under WSL2 the old detector
admitted a median 30,438 scan pages in observed order versus seven in
original order. A bounded window might recover protection. A reuse rule
might handle shuffled scans better but lose on shifts. The null result is
to retain current policies. The [candidate decision](../docs/decisions/0006-policy-controls.md)
fixes both choices. Do not select a different parameter after seeing results.

1. Gate all paths on identity, payload, pin, capacity and trace checks.
2. Run deterministic v2 controls for seeds 42 and 17. Replay aligned,
   shuffled groups of 4, 16 and 64 B requests, fully shuffled B, repeated
   and alternating ranges, shifts during and after a scan, recurring hot
   pages, uniform and A alone. Run the exact detector, window-32,
   resident-2q, LRU, CLOCK and uncached. Report matched byte budgets of
   16 and 32 MiB for small, including all cache state and flights.
3. On stored v1 small mixed seed 42 depth 16 scan-resistant records,
   replay original, dispatch and lookup sequence at 32 MiB. Keep warmup
   separate. A counterfactual replay cannot establish concurrent latency.
4. Use uninstrumented buffered file pairs on small seed 42, 32 MiB,
   primary depths 1 and 16 and diagnostic depth 4. Primary workload is
   mixed. Test the same controls under controlled disorder and reuse.
   Reserve seed 101 for independent confirmation. Keep machine profiles
   separate. Use the same physical host for each pair and avoid competing
   jobs. Report which cells were run. No extrapolation to untested cells.
5. Freeze LRU or CLOCK by lower median bytes from three separate
   calibration pairs per workload, depth and budget. Break ties with LRU.
   Use five A/A pairs and five alternating pairs per comparison. Apply
   the existing [noise rule](README.md#comparison-protocol) and show
   individual results. Keep instrumentation overhead pairs separate.
   Do not pool unlike machines, seeds or parameter sets.

Require complete responses, at least 20% lower file bytes on mixed,
at most 5% median loss in A p99 and throughput per control and at most
10 seconds per B scan interval on these profiles. Inconclusive timing
cannot pass. Record all losses. A-only workloads have no scan deadline.
Allow at most 12,000 worker seconds, 220,000 lane seconds, 768 MiB peak
benchmark RSS and 12 GiB retained evidence per physical host for the
study. Reserve time for confirmation. Use bounded subcampaigns and
explicit attempt limits. No claims of physical or SQL improvement.

## Reproduction

See [recorded results and limitations](policy-results.md).

Use a clean checkout and a locked release build. Use `python3` if needed.
Keep the same checkout and executable for one study. Use a fresh root
for a changed build. Complete the [reader checks](../AGENTS.md#verification)
before timing and keep the physical host idle during trials.

```sh
cargo build --locked --release -p andar-bench
python -m lab.study serial
python -m lab.study run mixed
python -m lab.study run order-16
python -m lab.study run repeat
python -m lab.study run shift-during
python -m lab.study run uniform
python -m lab.study run shuffle
python -m lab.study run alternate
python -m lab.study run shift-after
python -m lab.study run recurring
python -m lab.study run alone
python -m lab.study run order-4
python -m lab.study run order-64
python -m lab.study run mixed --seed 101
python -m lab --root runs/study confirm study-mixed-42 --against study-mixed-101
python -m lab.report
python -m lab --root runs/study serve
```

For order replay, replace the first serial invocation with the following
when the original 4a campaign is under the default root. Verify the
candidate, stage, attempt, profile, seed and depth in the source journal
first. Keep each environment separate. The frozen v1 job indices below
are the five depth-16 observed scan-resistant members.

```sh
python -m lab.study serial runs/lab/order/69-1/order.csv runs/lab/order/73-1/order.csv runs/lab/order/77-1/order.csv runs/lab/order/81-1/order.csv runs/lab/order/85-1/order.csv
```

Replay verifies key identity, cardinality, unique ordering ticks and
the warmup boundary. It uses immediate fills for all three orders.
Use 4a's publication replay for concurrent fills. Each serial invocation
runs each case twice and rejects differing output. The private evidence
binds the input, observation and build. Simulations count 8,192 payload
bytes per miss. Buffered reads include another eight record bytes.
All six variants charge the same per-policy state layout when cached.
Uncached has no cache allocation. No alternative receives a scan hint.

The [12 controls](../workloads/README.md#policy-controls-in-trace-v2)
use a fresh verified snapshot per campaign. Re-run a `run` command to
recover a lost process with its original budget. Inspect a definition
with `python -m lab.study definition mixed`. Each mixed campaign has
189 pairs and at most one extra attempt. Each other campaign has 66
pairs at depths 1 and 16 and at most one extra attempt. The two mixed
campaigns and eleven controls together reserve at most 10,200 seconds,
172,200 lane seconds and 12,160 MiB of artifact limits. Keep space
for setup, serial diagnostics, private journals and CSV exports.
Limits apply to benchmark attempts. Setup and reporting are separate.

### Reading private evidence

`python -m lab.report` produces CSV views in the ignored study root.
Use the same generator as the recorded study. A changed input digest
stops reconstruction. Keep each journal and its raw artifacts.

- `serial.csv` includes the budget, slots, metadata, hits, misses,
  rereads, resets and scan admissions. It shows LRU and the lower-byte
  serial control independently. Equal counts select LRU.
- `attempts.csv` includes failures, retry generation, reason and duration.
- `pairs.csv` retains both absolute observations and signed changes.
  Shared readers are misses without an extra file request. Measured
  rereads equal measured file requests less distinct keys first seen
  after the warmup barrier. An absent scan has no measured latency.
- `estimates.csv` separates every depth, stage and candidate. It includes
  absolute quartiles for both roles, paired quartiles in percent, valid
  count and the A/A band. Probe counters are available only for observed
  members. A single observed counter has no corresponding uninstrumented
  delta. The observation stage measures one policy against itself.
