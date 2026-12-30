# 7b.2 follow-up · Request widths before timing

Registered before new measurements. The [first run](observer-exposure-results.md)
exposed shared reads but did not exercise combined requests during the
measured passes. Hypothesis: increasing shared buffers while keeping the
heap fixed can expose combined reads on every pass without losing the
stream of shared misses. A configured limit is only an upper bound.

## Fixed work and budget

Reuse the [7b.2 packet, fixture, SQL, order and isolation](observer-exposure.md).
Use the reviewed PostgreSQL 19.0 binaries and a new disposable cluster
per method and limit, in order sync 8, sync 128, worker 8, worker 128 KiB.
Keep the 400,000 rows, 1,770 heap pages, one backend, concurrency 16,
no parallel queries, 64 MiB warm and fault controls, two CPUs, 512 MiB
container, 900 seconds and 128 MiB of retained output per cell.
No network, host mounts, host cache changes or candidate timing.

Restart for each profile at 2, 4, 8 and 16 MiB in that order. Run stream
then cold at each size. Keep one excluded warmup, 32 untimed executions
and the final answer. Evict only the fixture before each cold execution.
Use 2 MiB as the historical reference and 8 KiB as the single-page
control. Preserve every cell, including low exposure and rejected runs.

## Decision

Require the original plan, answer, record, fault and replay checks.
Count completed requests by length for each of the 32 passes separately.
Exclude planning, warmup, answer and fault work from width statistics.
For each pass require the weighted histogram to equal shared reads.
At 8 KiB require exclusively single-page requests. At 128 KiB require
at least half the shared pages in operations of two or more pages on
**every** pass. Require at least 1,328 shared reads per stream pass and
all 1,770 per cold pass. Report failed passes separately by criterion.

Only a buffer size meeting all conditions for both methods, limits and
profiles is eligible for a separately registered stock study. Prefer the
smallest qualifying size. Compare two complete offline reports byte for
byte. Check counts independently from raw records and replay on ARM64
when capacity permits. Never pool timings. Keep the 24-pair stock gate
and [7c hold](../docs/decisions/0016-range-observer.md) unchanged.

## Result

No size qualified in the original matrix. The 2 MiB reference reproduced
the [earlier observation](observer-exposure-results.md). Larger buffers
reduced the minimum number of shared reads on stream scans. Only 16 MiB
enabled sustained multi-page operations in the tested range.

The two methods gave identical counts. Each row describes 32 stream and
32 cold passes per method and limit. Shared read ranges and exposure
failures were identical at 8 and 128 KiB. The last two columns give the
minimum percentage of shared pages in combined operations at 128 KiB.
All requests at 8 KiB were single-page. Cold always read 1,770 pages.

| Buffers MiB | Stream reads | Stream below 75% | Combined stream | Combined cold |
|---:|---:|---:|---:|---:|
| 2 | 1,546–1,738 | 0 | 0% | 0% |
| 4 | 1,290–1,738 | 17 | 0% | 0% |
| 8 | 810–1,738 | 19 | 0% | 0% |
| 16 | 746–1,738 | 19 | 99.74% | 99.94% |

Protocol 90a1e73 preceded capture at c47be3c. Both offline reports were
byte-identical to the initial analysis. At 2d18885 a separate Windows
host independently counted 1,476,762 operations and 1,605,124 pages
across 1,024 measured passes directly from the A1 records. It agreed on
every width histogram and the empty set of eligible sizes. A native
ARM64 build replayed the full journals with 22 Rust tests and 22 focused
Python tests passing. The report matched after CRLF normalization.
The first ARM64 source bundle omitted the policy module and failed to
build. The complete bundle used the same journal bytes.

## Larger working set

Registered after the above results and before a second untimed study.
Hold 16 MiB fixed and increase the table to 1,000,000 rows, 4,425 heap
pages and aggregate 3,500,003,500,000. Hypothesis: the larger heap can
restore the minimum shared reads while retaining combined operations.
The buffer count alone cannot guarantee this. Require at least 3,319
shared reads on every stream pass, all 4,425 on every cold pass and the
same per-pass width rules. Use 160 MiB only for the export, warm and
fault controls so the heap stays below a quarter of that buffer pool.
Retain the four method and limit combinations, all answers, 32 passes
per profile, the original budgets and both independent checks. No change
to the failed 400,000-row result or permission to run candidate timing.

### Larger heap result

The protocol was committed at 304af4a before the run at f48f402. All
256 measured passes met both requirements. The table shows counts per
method at the 128 KiB limit. Sync and worker gave identical distributions.

| Profile | Shared pages per scan | Single-page requests | Two-page requests | Three-page requests |
|---|---:|---:|---:|---:|
| Stream | 3,401–4,393 | 43 | 43 | 41,525 |
| Cold | 4,425 | 32 | 32 | 47,168 |

The widest measured request was **24 KiB**. Even the least combined
scan returned over 99.9% of its shared pages in multi-page requests.
At 8 KiB every operation covered a single page and both profiles
reproduced the 128 KiB page counts. These are PostgreSQL requests.
Device traffic and observer cost remain unknown.

Two complete offline replays matched the initial report byte for byte.
The independent Windows decoder counted 710,294 operations and
1,065,216 pages across the four cells. The ARM64 replay matched after
line-ending normalization, with 22 Rust and 23 focused Python tests
passing. Both machines used the controller's synthetic captures. This
does not establish the behavior of PostgreSQL on other hosts.

## Next stock control

Register a separate stock-only measurement at one million rows and
16 MiB. Hypothesis: the additional work makes repeated execution of
identical stock scans stable within the original threshold. Retain the
[original stock order and budgets](observer-exposure.md), 32 measured
passes, one warmup, both limits, both methods and both profiles. Require
the qualified width journal before launch. The unmodified server cannot
report operation widths. Compare every scan's shared reads and hits to
the corresponding untimed reference. Retain mismatches and all noisy
pairs. No trimming, retries or selecting favorable cells.

Require all 24 stock pairs to match work, satisfy the larger exposure
floors and differ by at most 5% relative to the first member. Record
the complete reports twice offline. Only a separate review can approve
a candidate study. The six historical failures remain part of the record.

### Independent guest control

Before collecting times, move the entire experiment to one idle x86-64
host with a dedicated Linux VM. Give the guest four virtual CPUs and
8 GiB for this run. Keep the two-CPU, 512 MiB container limits and all
other budgets above. Verify the pinned image and packet in the guest.
First repeat the untimed million-row study there. Require its own
qualified journal and independent recount before launching all 24
stock pairs on that same guest. Use a single boot for both stages.
Reject a run interrupted by household use or competing work.

The hypothesis and 5% threshold apply within this guest only. A pass
can support a cost study on this setup alone. It cannot qualify another
host. Preserve each pair, the two full offline replays and a separate
ARM64 replay where available. Do not select the better of two hosts.

## Reproduce

Use the [binary packet and reference journal](observer-binary.md#reproduce)
from 7b.1 and a clean, locked build. The examples use fresh output
directories. Only commands with `--run` start disposable containers.
Do not run a timing study alongside other work on the same host.
For a separate offline host, include the workspace manifests, lockfile,
crates, `policies/candidate.rs`, `lab/` and `bench/observer/check_widths.py`
from the pinned revision. Transfer only the required synthetic journals
and reports alongside the sources. Verify checksums before replay and
build the Rust reader natively on that host.

```sh
cargo build --locked --release -p andar-core --example frozen
python -m lab.exposure widths runs/widths runs/capture --run runs/binary-build/binary.tar
python -m lab.exposure million runs/million runs/capture --run runs/binary-build/binary.tar
```

For each journal replay twice with new output names. Compare the full
reports byte for byte. Repeat the commands below with `widths` in place
of `million` for the first matrix. The standalone recount checks request
lengths directly against the binary records. It does not replace the
SQL, recovery or Rust checks.

```sh
python -m lab.exposure million runs/million runs/capture > runs/million-a.json
python -m lab.exposure million runs/million runs/capture > runs/million-b.json
python bench/observer/check_widths.py runs/million runs/million-a.json
```

The [guest run](observer-guest-results.md) completed with four pairs
outside the limit. The following stock commands remain opt-in. The first
command revalidates the million-row journal before launch. The second runs
offline and must reproduce the recorded width digest. Inspect each
pair and require `passed` to be true. Never rerun a noisy pair to
replace a result.

```sh
python -m lab.exposure million-stock runs/million-stock runs/capture --width-journal runs/million --run runs/binary-build/binary.tar
python -m lab.exposure million-stock runs/million-stock runs/capture --width-journal runs/million
```
