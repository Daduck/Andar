# Native file comparison

This refines the [4g protocol](../scale-language.md) before timing.
Keep Rust's existing release engine as the reference. The Blood reader
uses a dense slot index, packed hints and explicit page copies. Include
the entire cache state in 32 MiB. Count transient per-reader request and
answer buffers separately and report process peak memory. D1 begins
with identical slots. Reserve the complete flight pool for concurrent
tests and report any capacity mismatch. A different capacity, missing
metric or different delivery guarantee limits the claim.

Use immutable small snapshots and canonical v2 inputs. Both engines must
validate every synthetic word, checksum and identity before timing. Use
a fresh reader per member, 20,000 warm requests and one measured epoch.
Time page delivery without the independent synthetic byte oracle. Return
a complete page for each request. Require a preflight for each policy,
input and depth. Every measured sample must account for the original
request. Require concurrent overlap for D4 and D16. Keep observed order
diagnostics separate from latency data.

1. Exercise direct, LRU, CLOCK, Q2, second-4096-8 and weigh-3. Check
   all 12 workloads at seed 921011. The simulator used the same
   development seed. Do not select any new policy.
2. Use weigh-3 for paired inference. Prioritize mixed and repeat at
   both primary depths, then the remaining workloads in the order
   defined in check.py. Use diagnostic seed 42 for mechanism checks
   and depth four. Reserve 931021 for independent confirmation only
   after the development gates pass. Keep every failure.
3. For each qualifying cell first run five alternating pairs of Rust
   against itself, then five of Blood against itself, then five
   alternating Rust and Blood pairs. Start with the reference first.
   Use unrounded signed relative improvements. Compare the inclusive
   IQR with the larger of the two absolute local A/A quartile bounds.
   Bounds over five percent leave the metric unresolved. Compare
   deterministic byte counts exactly at identical D1 capacity. Never
   pool raw samples across computers.
4. Use monotonic wall time, nearest-rank percentiles and scan span
   from the first B start to the last B completion. Count 8200 bytes
   per source read. For CPU and peak RSS compare whole native process
   measurements on each host. Label process CPU separately from
   timed-region CPU. Preserve differences in harness work, including
   initialization, sampling and reporting. No inferred device reads.
5. Budget 1,200 seconds initially for correctness and compilation,
   4,800 for direct comparisons and 1,200 for confirmation and
   diagnostics out of the 7,200-second language allocation. Record
   consumption and reallocate only unspent time. Stop on invalid
   evidence or resource exhaustion. Do not downgrade correctness to
   complete a timing matrix.

## Native runner

Use a fresh destination and the same three paths as the order check.
First run the diagnostic. Keep each invocation within the remaining
physical allocation. The development run below needs a separate root.
Use the diagnostic to forecast capacity before starting a full study.

```sh
python experiments/blood/compare.py target/release/andar-bench target/release/examples/decisions runs/blood-build/blood-cache runs/native-check --study diagnostic --seconds 300
python experiments/blood/compare.py target/release/andar-bench target/release/examples/decisions runs/blood-build/blood-cache runs/native-dev --study development --seconds 4800
python -m lab --root runs/native-dev export
```

Keep the local compiler on the session path. Each cell stores the observed
validation order beside the private SQLite journal. The runner uses
the existing Rust epoch command, fresh processes, the same slot count
and a parallel Blood reader at every depth. It records process CPU,
per-engine peak RSS, elapsed sample time, cache allocation and file
counts. CPU includes process setup but excludes separately launched
samplers. Blood emits packed samples and Rust summarizes in the child.
The request timer includes an answer barrier in both. The compiler may
optimize copies differently. These are implementation comparisons.

## Replay

From the repository root, recompute scores, regenerate inputs and verify
the observed preflight order against the Rust oracle for every cell.
Use the same reference example as the original run.

```sh
python experiments/blood/audit.py target/release/examples/decisions runs/native-check runs/native-dev
```

The journal retains normalized member metrics and raw-output digests.
It supports offline recomputation of verdicts and validation of the
saved order. It cannot regenerate an OS schedule or remeasure elapsed
time. Keep each journal and its binary orders together.

## Transfer test

Hypothesis: smaller recency links improve lookup p99 or throughput
independently of language and cache capacity. Test the supplied
[patch](links.patch) only in a disposable copy of 20dd111. Keep the
reference copy intact. The patch narrows both list links to u16 and
reserves the maximum value as the end marker. The experimental constructor
rejects more than 65535 slots. Hold the original 8241-byte capacity
divisor fixed on x86-64. Charge actual bytes. This deliberately leaves
some space unused.

Run `git apply --check` and `git apply` with the patch path inside the
disposable checkout. Check its diff, run the workspace tests and build
the release with `python -m lab.slot`. Keep that dirty diagnostic binary
outside the pool. Use two 32 MiB readers on the same host with 4047 slots,
the same compiler, seed 42, mixed and repeat, D1 and D16. Use the same
two local A/A panels and five implementation pairs, with a 300-second
ceiling. Run the following from the review tree with the reference
and modified executable paths substituted for the uppercase words.

```sh
python experiments/blood/links.py REFERENCE MODIFIED runs/links.jsonl
```

This tests a single metadata mechanism. A small or unresolved change
does not justify exposing a capacity limit in the general Rust engine.

## Windows file handles

Hypothesis: per-lane file handles remove serialization on one Windows
file object at D16. Apply [handles.patch](handles.patch) **alone** in
a fresh copy of the same reference. Keep synchronous seek_read, cache,
policy, allocator, checksums and thread count fixed. Use 16 independent
opens of the same immutable private snapshot. Check each header and
length and charge the added 120 bytes inline. Keep 4047 slots. Kernel
object memory is outside this count. Each read selects its lane through
thread-local storage. D1 is the negative control. Use the same transfer
test, a fresh output file and an additional `--mechanism handles`.
This tests a potential bottleneck without assuming which Windows read
path the Blood runtime actually took. Do not mix it with the link patch.

## Additional diagnostics and reporting

Use the following command separately with each Rust executable. It uses
the existing instrumented trial on seed 42. The temporary CSV is checked
by the Rust replay, summarized and discarded. Retain the summary with
its digest. Never mix these samples with the timing panels.

```sh
python experiments/blood/observe.py REFERENCE runs/observed.jsonl
```

To reconstruct the [aggregate tables](matrix.md), pass the Rust oracle,
the first host's D4 journal, the two development journals, then the
first host's link panel and the two handle panels in the same host order.
The last three inputs are the member JSONL files. Substitute local paths.

```sh
python experiments/blood/matrix.py ORACLE D4 DEV1 DEV2 LINKS1 HANDLES1 HANDLES2
```

## Resource forecast for E7

The previous pool completed 50 sustained probes in addition to the
independent panels. A stream of 160 per configuration leaves headroom
even at three times that probe count. The previous ten two-job blocks
charged 802 Windows seconds including dual work. The new short controls
assign 66 jobs to that host. Simple proportional scaling suggests
roughly 3,530 seconds plus 64,800 scheduled seconds. This leaves about
5,170 group seconds for drains and variance. This is a forecast.
Observe the real ledger and apply the 73,500-second cap even if the
final control must end early.
