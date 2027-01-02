# AndarDB

AndarDB is an experimental Rust storage engine for PostgreSQL 19. Can one
machine serve more databases while keeping small lookups fast during a
large historical scan? The current lab tests that question with synthetic
pages and a separate PostgreSQL control.

| Component | Status |
|---|---|
| Trace simulator | Verified locally |
| Local file reader | Verified locally on Windows, macOS and Linux under WSL2. Immutable snapshots only |
| File handle reuse | [Opening versus verification](experiments/handle-study.md) and contention at 1, 4 and 16 readers |
| Local SSD cache | [Model and file counters](experiments/tier-study.md#results) show where reuse saves source reads and where it only adds writes |
| Experimental file format | [Five segment sizes](experiments/segments.md#result) reduced range calls but increased metadata. Keep v1 |
| PostgreSQL 19 | [Stock pressure study](experiments/pressure-results.md) and [offline fixture pages](experiments/frozen-results.md). No live adapter |
| Linux I/O | [Guest accounting](experiments/io-results.md) at two memory caps. ARM64 file verified. Physical device attribution open |
| Object storage | [Local cost and service model](experiments/object-results.md) verified. No remote client |
| Bounded campaigns | Offline runner and [private worker pool](docs/private-pool.md). [Windows and macOS pilot verified](experiments/physical-pilot.md) |
| Progress website across runs | [Read-only dashboard](docs/progress-website.md#research-dashboard), saved studies and separate live monitors |
| Private research timeline | [Rebuild and preview E8](docs/private-dashboard.md) with signed changes, reviewed snapshots and three independent machine signals |
| Presentation and dashboard | [Split deployment](docs/private-dashboard.md#split-deployment) with a static introduction and an owner-only research area. [Archive access verified during a controller outage](docs/private-dashboard.md#owner-outage-verification) |

The [7c.1 rehearsal](experiments/forward-units.md#rehearsal-result)
verified capture and recovery with simulated admission. The
[offline segment check](experiments/forwarding.md#offline-segment-result)
matched 3,660 pages after rollback. The [physical study](experiments/forward-units.md#physical-result)
verified all 288 activity receipts. Seven of eight SQL comparisons met the
budget. The decision requires all eight. The [stock calibration](experiments/restart-study.md#physical-stop)
stopped after two refusals. The [new stock study](experiments/quiet-window.md#validation)
passed both holdouts with a two-second pause. The [new matrix](experiments/forward-confirmation.md#physical-result)
passed all eight metadata comparisons. Six median SQL times increased.
[Offline fault checks](experiments/forwarding.md#offline-fault-result)
covered 268 synthetic pages. [Batch replay](experiments/forwarding.md#retention-result)
ruled out retaining copies until each metadata acknowledgement
within 256 KiB. [Two reserved slots](experiments/forwarding.md#independent-release-result)
released copies independently in an offline replay.
[Concurrent copies](experiments/concurrent-shadow.md#native-result) passed
offline ownership checks but missed 119,688 of 174,080 pages with 16
producers at 4 MiB. [Fixed arrivals](experiments/scheduled-shadow.md#normal-coverage)
at 20,000 ranges/s covered 261,120 synthetic pages without loss.
The [PostgreSQL probe](experiments/scheduled-shadow.md#verification-window)
located the verification window. With [separate processes](experiments/process-shadow.md),
all normal pages matched but only 10 of 15 runs met the timing bounds.
[Fresh paced arrivals](experiments/transaction-seal.md) passed 15/15
and sustained 20,000 ranges/s for 5 and 15 minutes. The hour trial
filled its 4 MiB pool in second 764 and missed 468 synthetic pages.
[Finite queue controls](experiments/lane-pressure.md) eliminated misses
from one delayed producer. [Reader assistance](experiments/reader-help.md#confirmation-result)
then eliminated 8,569 misses with one reader paused. When all producers
resumed together it still missed 7,745 pages. The candidate failed
qualification. [Live copies remain on hold](docs/decisions/0025-reader-assistance.md).

[Shared file guards](experiments/handle-contention.md#results) reduced
observed lock waits without meeting the two-host tail and throughput
requirements. [Online admission](experiments/adaptive-tiers.md#simulation-result)
missed the cost target. [Buffered file checks](experiments/adaptive-files.md#results)
verified the write penalty from 512 MiB through 8 GiB. Keep defaults unchanged.

The [7a check](experiments/frozen-results.md) recovered all 730 exported
pages from two disposable PostgreSQL 19 clusters through the Rust reader.
The [7b observer](experiments/observer-results.md) matched all 222 scan
pages across 18 or 222 operations and replayed 22,320 completed pages
offline. Three timing controls were noisy. The remaining comparison
showed a 9.99% median loss. A lower-cost measurement is needed before
testing a live adapter. The [million-row follow-up](experiments/observer-widths.md)
exercised multi-page reads in all 128 scans at the wider limit. The
other 128 scans used only single-page reads. The largest observed
request was 24 KiB with a 128 KiB limit. In the [independent guest
control](experiments/observer-guest-results.md), all 1,536 measured scans
matched the reference but four of 24 pairs exceeded 5% variation.
The [guarded follow-up](experiments/observer-activity.md#result) matched
all 144 host checks. Five of 24 pairs exceeded 5% in this separate run.
The [guest scheduling diagnostic](experiments/observer-scheduling.md#rejected-run)
was rejected when I/O worker counts changed. Three pairs exceeded 5%.
The slower backends in those pairs used more CPU and waited less in the guest run queue.
The [eight-scan follow-up](experiments/observer-groups.md#result) tracked
four new I/O workers during timing. Neither pair with new workers
exceeded 5%. Four other pairs did, and only one concentrated at least
half its slowdown in the first eight scans.
The [CPU study](experiments/observer-cpu.md#result) was rejected when
a worker start shared a clock tick with the previous snapshot. Five
of 24 pairs exceeded 5%. In three of four worker-mode failures the
backend recorded a larger increase in kernel time than in user time.
The [untimed read-limit study](experiments/observer-limits.md#result)
tracked 11 new workers across 240 snapshots. With a 128 KiB limit
instead of 8 KiB, backend kernel CPU fell while worker kernel CPU
rose beyond the counter thresholds in 22 of 24 pairs. The largest
observed read in the separate reference was 24 KiB.
The [four-limit comparison](experiments/observer-reads.md#result)
found fewer calls, fewer voluntary context switches and lower CPU
in all 16 pairs where the reference combined more pages per read.
At 128 versus 24 KiB, the reference read the same ranges in the
same order. Overlap disappeared and stock CPU rose 31.32% at the
median. Request count alone cannot explain this difference.
In the [single-I/O control](experiments/observer-reads.md#control-result)
neither reference showed overlap, yet CPU rose in all eight
24 to 128 KiB pairs. More work shifted to the kernel even though
I/O worker call counts barely changed.
In [cold scans](experiments/observer-waits.md#cold-switch-results)
at 16 MiB, PostgreSQL often submitted the next read while earlier
pages remained at 24 KiB. At 128 KiB it usually had none left.
The [boundary moved](experiments/observer-waits.md#connection-limit-result)
when we changed the connection ceiling with just one client.
[Deferring the next read](experiments/observer-waits.md#fixed-width-intervention-result)
raised median paired CPU by 29.79% at a fixed 24 KiB in a diagnostic
build. At 128 KiB it changed by −1.02%. The supervised stock wait
comparison remains inconclusive.
The [memory sweep](experiments/observer-memory.md#sweep-result) found
a large shift in when PostgreSQL issued reads between 32 and 64 MiB
of shared buffers. At a fixed 128 KiB read limit, [all six pairs](experiments/observer-memory.md#fixed-limit-sql-result)
returned the same sum faster at 64 MiB, even with zero shared heap
hits. The median reduction was 31.89%. Identical runs varied by up
to 7.81%, above the 5% limit. All six SQL comparisons remain
inconclusive. No AndarDB speedup or observer cost claim follows.

With [separate virtual CPUs](experiments/observer-placement.md#split-stock-result)
for the backend and I/O workers, all 24 stock observer controls met
the 5% limit. Recording range events with [fixed settings](experiments/observer-cost.md#fixed-settings-result)
passed all eight comparisons. The worst median overhead was 2.82%.
Both [forwarding trials](experiments/observer-forward.md#decision-after-the-replacement)
stopped on host activity. The first yielded 960 verified scans with
live forwarding. The separate [four-unit study](experiments/forward-units.md#sql-comparison)
captured 1,280 instrumented queries. A noisy stock control ruled out
qualification. Neither earlier interruption contributes a timing.
The [independent repeat](experiments/forward-confirmation.md#sql-decision)
used four new boots. Maximum stock drift was 1.98%. The largest
median overhead was 2.99%. PostgreSQL supplied every answer.
On a [two-million-row fixture](experiments/observer-placement.md#two-million-rows)
the stock query used 15.56% less time at the median with 512 instead
of 128 MiB of shared buffers when pages stayed resident. The forced
eviction comparison was inconclusive. The [frozen reader](experiments/observer-transport.md#frozen-replay-result)
matched 1,202,584 pages across a private process boundary. PostgreSQL
still serves every live request.

The [5b model](experiments/object-results.md) compared 10, 100 and 1,000
databases. At 100 databases one strategy saved 36.61% against point reads
but increased the worst measurable database's p99 by 38.75% against
no report. Keep the existing defaults. The Linux 5c probe reduced direct
guest traffic by 29.17% with smaller alignment on one filesystem.
An app still needs PostgreSQL to serve SQL and own the data. A possible
[shadow reader](docs/decisions/0003-tiered-roadmap.md#postgresql-integration)
requires its own evidence before even a frozen subset can be considered.

The [5a SQL study](experiments/pressure-results.md) completed 205
members per host on Windows x86-64 and macOS ARM64. At 2,000 scheduled
lookups/s, fixed reports caused verified Linux memory pressure without
a replicated material lookup loss. Latency uncertainty remains.
See the [local SQL monitor](experiments/pressure-run.md#review-and-monitor).

In the [three-worker study](experiments/scale-results.md), three machines
finished 91 probes in six hours versus 70 on two (+30%). With fixed
short batches the third worker reduced throughput by 7.78%. The
[recovery pilot](experiments/scale-pilot.md) verified reassignment.
The separate [Rust and Blood comparison](experiments/blood/results.md)
reproduced file answers on two Windows hosts. Rust remains the reference.
See the [previous two-host results](experiments/sustained-results.md).

On the [first small run](experiments/first-results.md), scan-resistant admission
requested **20.4% fewer file bytes** than LRU at depth one. At depth 16 under
WSL2 that advantage shrank to 4.5%. The experiment did not establish a
latency improvement or physical disk savings.

## Run a campaign

Use a clean checkout, stable Rust, Git and Python 3.10+ with SQLite on
Windows, macOS or Linux. The worker and website use the Python standard library.
Run these commands from the repository root. On macOS or Linux use `python3` if needed.

```sh
cargo build --locked --release -p andar-bench
python -m lab init experiments/local.json
python -m lab serve
```

Open [the local monitor](http://127.0.0.1:8765/). In another terminal run
`python -m lab run first`. One campaign tests CLOCK and scan-resistant
against fixed LRU on eight seeds. Use `python -m lab pause first` and
`python -m lab resume first` to drain and restart. Keep the checkout and
binary unchanged during a campaign. The worker can run without the website.

The [paired study](experiments/order-results.md) found that replaying
actual cache lookup order reproduced most of the additional reads under
WSL2 at depth 16. The median byte improvement fell to 1.80% in that series.
Read [the protocol](experiments/README.md#mixed-order-study) before running
`python -m lab init experiments/concurrency.json` and `python -m lab run order`.
Keep other benchmarks and builds off the host during timing.

The [4b comparison](experiments/policy-results.md) tested bounded disorder
and probation against exact admission, LRU, CLOCK and uncached reads. The
window recovered much of the lost mixed-scan benefit at depth 16. Both
new policies lost on repeated scans. Keep the existing defaults.

Use the [private pool guide](docs/private-pool.md) to enroll a reviewed
Windows, macOS or Linux worker. Start with one local queue. Add separate physical
hosts to run different experiments or verify one candidate independently.
The website cannot submit work.

## Run an autonomous search

Use the [single-host guide](experiments/campaigns.md#scheduled-local-search)
for scheduled windows, total budgets and recovery. Windows and WSL2 share
one worker slot. Use the same Windows account and keep `python.exe`
available to WSL. This short check screens reviewed policies on both arms.

```sh
python -m lab.slot
python -m lab.search --root runs/quick init check
python -m lab.search --root runs/quick run
python -m lab --root runs/quick serve
```

Open [the monitor](http://127.0.0.1:8765/). Choose a fresh root and the
`series`, `night` or `continuous` preset for buffered trials, engine
comparisons and independent checks. The [design](experiments/local-search.md)
keeps the original controls, raw history and default behavior intact.
In the [first one-host series](experiments/local-results.md) both searches
selected the same setting. It saved about 20% on mixed and more than
doubled file traffic on repeat. No variant qualified for promotion.

In the [reuse results](experiments/reuse-results.md), second-touch
admission saved about 14% of repeat traffic but missed the 20% mixed
target on both original and fresh inputs. A separate [ARM64 replay](experiments/reuse-screening.md#independent-arm64-replay)
matched the simulated behavior of one setting in 87 cells.

The [two-computer study](experiments/physical-results.md) reproduced a
19.69–19.74% saving on mixed file reads at depths 1 and 16. Both hosts
also saw worse lookup p99 against Q2 at depth 16 on repeat. All primary
campaigns finished. A lost confirmation remains excluded. A separate
mixed input saved 19.73–19.80% on the two hosts. Keep the defaults.
See the [runbook](experiments/physical-run.md) to repeat the
study and [add a worker](docs/private-pool.md#add-a-computer-with-two-public-fingerprints)
for independent jobs.

The [six-hour study](experiments/sustained-results.md) completed 5,700
paired file trials including the matched blocks and drain. The two
computers covered 63 distinct inputs in the six-hour window. Of the
[three finalists](experiments/protection-screening.md), weigh-3 saved
22.44–24.45% on repeat against LRU on fresh inputs. Lookup p99 still
missed the Q2 guardrail. Keep independent controls and the existing
defaults. See the [two-host runbook](experiments/sustained-run.md) and
[local contrasts](experiments/protection-confirmation.md).

The [reuse study](experiments/reuse-study.md) adds a seeded random arm,
three bounded policy families and separate measurement-quality checks.
For a first simulation, follow the [short explore preset](experiments/campaigns.md#precision-and-reuse-search).
For longer studies the monitor shows the search history, per-database
traffic, signed changes, uncertainty and independent checks.

[Monitor guide](docs/progress-website.md) · [Verification](AGENTS.md#verification) ·
[Research plan](PLAN.md) · [Backlog](BACKLOG.md) ·
[Campaign protocol](experiments/campaigns.md) ·
[Worker architecture](docs/decisions/0004-experiment-workers.md) ·
[Storage options](docs/decisions/0003-tiered-roadmap.md)

## Run the experiment

Use stable Rust (tested with 1.101.0), Git and Python 3.10+ for the host probe. No database or account is required.

```sh
cargo run --locked --release -p andar-bench -- demo --profile small --seed 42 --out runs/first
cargo run --locked --release -p andar-bench -- verify --run runs/first
cargo run --locked --release -p andar-bench -- compare --run runs/first --policies lru,clock,scan-resistant
```

Open `runs/first/report.html` locally. Pick a fresh output directory for each run. Try `--profile tiny` for a quick check. Compare A misses during the scan with the same interval in the alone control. All 32,768 scan requests must still complete in the small mixed workload.

## Read real pages

Allow 530 MiB free in addition to build space. The first command creates
a synthetic snapshot, checks every byte, and runs an uncached control,
LRU, CLOCK and scan-resistant admission at depths 1, 4 and 16.

```sh
cargo run --locked --release -p andar-bench -- file --profile small --seed 42 --out runs/pages
cargo run --locked --release -p andar-bench -- verify --run runs/pages
cargo run --locked --release -p andar-bench -- codec --run runs/pages
```

Read `runs/pages/summary.csv` for the file comparison. The optional codec
command prints two JSON lines. The [snapshot format](docs/decisions/0002-snapshot.md)
accepts arbitrary 8 KiB payloads through `andar_core::store::Layout::create`.
Use only synthetic data here. This prototype has no SQL adapter, live writes
or recovery protocol.

[Workloads](workloads/README.md) · [Protocol](experiments/README.md) · [SQL control](bench/postgres/README.md) · [Dependencies](THIRD_PARTY.md) · [Apache-2.0](LICENSE)
