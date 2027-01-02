# Progress website

The website answers three questions. What is running?
Which changes helped or hurt? Can the evidence be reproduced? It covers
many campaigns over time. The existing per-run HTML report remains available
offline for detailed simulation analysis.

## Research dashboard

In a split deployment the public introduction at `/` links to the
private `/dashboard/`. All saved studies, scripts and history live
under that prefix. The separately protected status object stays at
`/status.json`. See [activation and rollback](private-dashboard.md#split-deployment).

The private overview follows the path from the engine prototype to a
working PostgreSQL application. It shows the current blocker, next steps
and three machine signals. The milestone strip records decisions without
inferring a percentage or delivery date. Use the same entry point across
studies. Dedicated run monitors are diagnostic tools.

The roadmap highlights active milestones from the [plan](../PLAN.md#dashboard-milestones).
When none are active, it shows the first planned step with its state.
An offline test can be planned while the corresponding live test is blocked.

| Private address | Contents |
| --- | --- |
| `/dashboard/roadmap/` | Storage and platform tracks from the plan, acceptance checks and remaining migration work |
| `/dashboard/machines/` | Last contact, availability and reported work |
| `/dashboard/experiments/` | Current findings, historical changes and eight saved studies |
| `/dashboard/experiments/7c.2/` | Restart calibration and why it stopped |
| `/dashboard/experiments/7c.2b/` | Stock calibration and independent validation |
| `/dashboard/experiments/7c.3/` | SQL costs of forwarding metadata |
| `/dashboard/experiments/7d/` | Page retention budget and single-owner replay |
| `/dashboard/experiments/7d.1/` | Offline ownership and cancellation |
| `/dashboard/experiments/7d.2/` | Native coverage, losses, drain and cost |
| `/dashboard/experiments/7d.3/` | Earlier live prerequisites and decision |
| `/dashboard/experiments/7d.4/` | Scheduled coverage by reader, width and rate |
| `/dashboard/experiments/7d.4c/` | Frozen heap and lock challenges |
| `/dashboard/experiments/7d.4d/` | PostgreSQL verification metadata |
| `/dashboard/experiments/7d.6/` | Process timing, issue delays, cleanup and coverage by rate |
| `/dashboard/experiments/7d.6c/` | Source lifetime, delayed replies and historical prefix replay |
| `/dashboard/experiments/7d.7/` | Fresh arrivals and worst seconds by minute for reviewed stages |
| `/dashboard/experiments/7d.7b/` | Transaction-owned synthetic receipts and owner boundary |
| `/dashboard/experiments/7d.8/` | Finite stalls, full-page verification and remaining losses |
| `/dashboard/experiments/7d.8b/` | Paired reader losses, scheduled p99 and the first 500 µs of recovery |
| `/dashboard/experiments/7d.5/` | Live pilot decision and next checks |

The loopback reader serves these same views without the `/dashboard`
prefix. For example, start it with all eight reviewed studies and a
matching immutable edition to include the historical timeline.

```sh
python -m lab.dashboard runs/review --port 8792 --archive "$site"
```

Open [the development overview](http://127.0.0.1:8792/). The reader
checks the edition digest and all eight projections after applying the
same redactions as the publisher. Only the history index and snapshots
are attached to loopback. Omitting `--archive` keeps the standalone
reader available for a subset of studies.

The old `/#workers` bookmark opens the saved 5a study when installed.

The [E8 operator guide](private-dashboard.md) covers immutable editions,
the historical timeline and live readings. The instructions below also
support a subset of studies in a standalone local reader.

1. Follow the [5b replay](../experiments/object-results.md#reproduce).
   Inspect the exported `5b.json` against the publication boundary below.
   Never pin the private CSV, raw evidence or a worker configuration.
2. In the review directory create `pins.json` mapping each reviewed study
   key to the lowercase SHA-256 of its exact JSON bytes. For a single
   reviewed export run the following from the repository root.

```sh
python -c "from pathlib import Path; import hashlib,json; p=Path('runs/review'); (p/'pins.json').open('x').write(json.dumps({'5b':hashlib.sha256((p/'5b.json').read_bytes()).hexdigest()}))"
python -m lab.dashboard runs/review
```

The reader checks the top-level shape and pins before serving. A pin binds
an operator review. It cannot sanitize a nested field. Use only trusted
local projections. Other optional keys are `5a` (pressure), `e6` and `e7`
(pools), and `4g` (native). Each file uses the corresponding lowercase
key and a .json suffix. Save version 1 projections with empty campaigns.
Separate native and pool arrays from a combined monitor before review.
Restart after replacing reviewed files. Only listed study links appear.
Saved pages load once. Their worker clocks refer to the captured study.

For 5c, 7a and 7b follow the [guest](../experiments/io-results.md#reproduce)
and [PostgreSQL](../experiments/frozen-results.md#reproduce) instructions.
Build the frozen Rust example before offline review. Use a fresh output
directory to reconcile guest counters, reopen pages, challenge damaged
copies and regenerate the two SQL interval series. To include the
[range study](../experiments/observer-results.md#reproduce), supply
its retained journal as shown. Omit the option for historical counters
alone.

```sh
python -m lab.storage_view runs/io runs/width runs/pages runs/original runs/prepared runs/views --journal runs/journal
```

For the [7b.1 controls](../experiments/observer-quiet-results.md) and
[binary checks](../experiments/observer-binary.md), append
`--followup runs/quiet runs/capture 2026-12-30` to that command with
the actual journal paths and UTC review date. This replays both against
the original observer journal offline. Check all twelve stock differences,
work matches, record counts and replay totals against the independent
results. Keep the original 7b review date in the edition manifest.
Build from the previous source followed by a separately pinned new source
to preserve the original snapshot links. The follow-up adds two findings
without counting the original comparisons again. Neither estimates speed.

For [7b.2](../experiments/observer-exposure-results.md) also append
`--sustained runs/stock runs/check 2026-12-30` with that study's journals
and UTC review date. Verify the 24 differences, per-scan ranges and
untimed replay counts. Append this reviewed source after 7b.1. Both
sets of controls share the 7b page and retain separate historical JSON.

For the [independent guest](../experiments/observer-widths.md#independent-guest-control)
append `--guest runs/guest/stock runs/guest/million 2026-12-30` using
the actual UTC review date. Keep the same binary reference and all
earlier inputs. First check the host activity log and the guest's exit
and shutdown records. This guest series is diagnostic only because
overlap at the start of timing cannot be ruled out. The export
replays both guest journals, compares their build metadata and checks the
raw request lengths and SQL times independently. Review the 24 absolute
differences and the per-scan matches against the guest's own reference.
Keep this finding separate from the 400,000-row control and preserve the
older pinned sources in order. Never copy a guest bundle into the site.

For the [guarded stock study](../experiments/observer-activity.md),
append `--guarded runs/guarded/stock runs/guarded/million runs/guarded/host.log 2026-12-30`.
Use the separate host transcript and actual review date. The export
requires all 144 receipts to match before replay. Check the member
count, sample count and maximum gap against the private transcript.
Only those three activity totals accompany the comparison. Preserve
the earlier diagnostic and its qualification warning.

Inspect the three exported JSON files. After review, copy them beside
the other approved projections and pin their exact bytes under keys
`5c`, `7a` and `7b`. Never serve the source archives, file maps,
machine identities or SQL output. A guest counter is not a device sample.
The visibility page reports failed and reconciled intervals separately.
Its range view adds aggregate operations, faults, signed timing changes
and cache hits by member. Keep executable hashes, page sequences,
identifiers, generations and process logs out of the web directory.

Loopback is the default. On an approved trusted private LAN the optional
`--lan` argument takes a specific private host IPv4 address with a /24
prefix. It adds a listener on that address and requires the same subnet
and exact Host header. Plain HTTP provides no authentication or encryption.
Every device on that subnet with network access can read the selected
results. Keep it off public interfaces. No worker control, credentials,
directory browsing or firewall changes are required.

The visible dashboard refreshes status every 30 seconds. A legacy launcher can
supply the sample time and two network presence flags in west, south
order. Unknown, stale and unavailable signals stay distinct from online
presence. No signal grants permission to run. The standalone command
shows unknown peers. For a stable user-session deployment, install a
reviewed edition separately from a mutable checkout. Rebuild it with each
reviewed milestone. The standalone reader also needs the repository layout
with PLAN.md for its milestone table.

### Local forwarding journals

The optional [7c.1](../experiments/forward-units.md) panel reads the four
named series from the controller's matrix directory. Use an existing
reviewed dashboard and an existing matrix root. For a local rehearsal run

```sh
python -m lab.dashboard runs/review --port 8791 --matrix runs/rehearsal --rehearsal
```

For physical journals select their separate matrix directory and omit
`--rehearsal`. Only the loopback dashboard exposes `/forwarding.json`
when configured. The LAN listener, hosted edition, exported history and
fleet status schema receive no journal feed. Keep all raw logs private.

The panel refreshes alongside the machine checks while visible. A member
counts after three ordered receipts. A second attempt starts at zero
and retains the earlier interruption reason. Partial logs older than
three minutes show no recent receipts. A missing log cannot establish
whether a machine is idle. Recorded means the transcript reached 24
members, pending separate verification. No timing verdict or authority
to launch comes from this panel.

For browser verification run the Playwright CLI procedure in
[AGENTS.md](../AGENTS.md) on port 8789 with `lab/dashboard-browser.js`
and all eight studies installed. It exercises mobile and desktop views,
both comparison signs, incomplete work, saved links and a lost signal.

## Run locally

Start `python -m lab serve` at the repository root and open
[the monitor](http://127.0.0.1:8765/). Run a [campaign](../experiments/campaigns.md#run-locally)
in another terminal. Keep the same port and lab root when restarting.
The process binds only to IPv4 loopback. Use Ctrl+C to stop the server.
The worker can continue independently. Run `python -m lab export` to rebuild
`runs/lab/progress.json` without starting HTTP.

Use `python -m lab --root runs/alternate serve --include runs/previous`
to compare trusted local journals. Additional roots are opened read-only.
Give every campaign on a machine a unique alias. These are local views
of completed or active studies. The monitor has no submission endpoint.
Machine numbers are aliases assigned in journal order. A guest OS on the
same host is a separate measurement environment.

The first view shows simulation and policy comparisons. Expand campaign
details for budgets. Use Filters and select Stage to isolate calibration,
A/A or observer overhead. The trial history retains every stage by default.
Graphs show individual pairs. The side panel reports the last visible pair
and cumulative series statistics through that pair, including earlier
observations before a date filter. Expand the table for exact observations
and the trial for per-database results and observed order replay.
A pending best means no independently confirmed result is available.
Verified trials do not promote themselves. The policy matrix shows paired
changes for each candidate, machine, campaign, workload, depth and local
reference. Bar lengths saturate at 50% in either direction. The numeric
labels retain the full change. Candidate RSS uses visible pairs. Select a local series
in the matrix to plot peak RSS against paired A throughput. Its legend
lists the same values. Inspect each trial for both absolute values and
generator version.

For a [private pool](private-pool.md), point the monitor at the coordinator
root. Each worker card shows its anonymous resource group, last contact,
activity and latest heartbeat progress. A missing heartbeat for the longer
of 12 seconds and the lease interval appears offline. The browser computes
this from UTC. Pool history records excluded, late, duplicate and conflicting
receipts independently of accepted campaigns. Leases appear before their
trials. Successful trials receive coordinator timestamps on receipt, so
time gaps during a network outage describe delivery. The worker-hours
axis uses measured durations. No raw membership records leave the journal.
Multiple aliases and resource groups do not prove physical separation.

To record a separate check, reserve different seeds in a second definition
before testing. Change only the alias and seeds. Complete both campaigns
on the same build and host. After review use
`python -m lab confirm first --against holdout` with the actual aliases.
The journal keeps this link even for a negative result. The site labels
the original median confirmed only for matching metrics, depth, candidate,
workload and reference that improved in both complete series. A metric
can be confirmed while a different guardrail fails. The link never promotes
a policy or combines measurements across runs.

## Search monitor

For a [local search](../experiments/campaigns.md#scheduled-local-search)
use `python -m lab --root runs/night serve` or substitute your own root.
Search history is reconstructed in a read transaction. Use `--include`
for previous roots. Each search keeps its own score history and worker
time. The controls below the search view apply to ordinary campaigns.

- Check the current round, reservation, next eligible UTC start, time,
  lane seconds, peak RAM, disk, outscored settings and lost attempts.
  An old reservation prompts a worker check. Connected indicates a fresh
  export. It does not prove a worker is alive.
- Each arm shows the signed score at each step and its best to date.
  Hourly gain uses the first shared anchor as zero. A short run can
  produce a large, unstable hourly rate. Expand the selection history
  for lineage and compare parameter effects at 16 and 32 MiB.
- Switch between policy, engine, direct, calibration, A/A, observer cost
  and independent checks. Read the medians, paired change, inclusive IQR
  and noise band together. The chart follows a single contrast across
  occupied pair time. The best median starts at five verified pairs.
  A cell can fail despite a positive median.
  The descriptive frontier compares five observed costs within one
  schedule, depth and reference. It excludes missing costs and cannot
  establish a winner. Reserved cells use anonymous labels. Seeds,
  schedule identities, raw pair files and input digests stay private.
- A screen verifies deterministic simulated bytes. Only the file panel
  shows buffered measurements. Independent checks never influence
  candidate selection. Partial series cannot qualify for review.

## Precision and reuse

For an [E5 study](../experiments/campaigns.md#precision-and-reuse-search),
open the read-only monitor from another terminal. Include earlier journals
to inspect histories independently. Each panel keeps its own OS, build,
reference and decision boundary.

```sh
python -m lab --root runs/overnight serve --include runs/precision
```

- **Repeated comparisons over time** appears for matching completed
  development contrasts. Match host and build identity, protocol,
  workload, fixed input, depth, epoch count, policy and reference. Keep
  each run's own band and pair count. A change starts a separate series.
  Export only an ordinal for the host and build group.
- **Measurement quality** reports the A/A bands, first versus second
  position, drift from early to late member levels, host load, warmup
  and peak memory. A settling pass and the instrumented trial are
  separate diagnostics. A pending band requires more pairs.
- **Search efficiency** separates first pass and full evidence by run.
  A higher bar means fewer cells lost over 5% simulated bytes.
  Compare rankings at matched counts and matched occupied seconds.
  An extension pays for the earlier stage. Overlap between arms is
  measured independently. The planner, shared controls and shared file
  work are identified separately. The first screen meeting the byte gates
  still needs file evidence.
- **Reuse and working set** shows measured-phase hits and admissions
  for A and B, evictions, returns, charged tags and usable slots. An
  empty workload means no such observation for this setting.
- **Buffered file evidence** separates independent checks, negative
  results, unresolved changes and incomplete panels. Absolute bytes,
  counts and CPU cover a whole member unless labelled per epoch. See
  the paired chart for the per-epoch traffic breakdown. The frontier
  uses complete contrasts with the same workload, depth and reference.
  No comparison crosses an OS or physical machine boundary.

## Delivery

Start with a local read-only website at a stable URL on the coordinator.
Regenerate a versioned snapshot from the [campaign history](../experiments/campaigns.md)
every five seconds. The browser polls every five seconds. Allow up to
60 seconds for an event to become visible while connected. Keep the last complete
snapshot if generation fails. Show the data timestamp, last successful
refresh and an explicit stale indicator when two refresh intervals pass
without a successful freshness check.

One machine must be sufficient. With multiple workers the same website
shows the combined history. Publishing to the internet, choosing a host and
adding a database are separate decisions. The site must never be required
for the queue to run.

## Views

| View | What the reader can learn |
|---|---|
| Overview | Active campaigns, worker activity and idle reasons, next scheduled round, queue length, elapsed worker-hours, remaining allowance, age of latest data and current reviewed baseline |
| Progress | Time series for each metric with a zero line, paired observations, median and spread, last result, best confirmed result and target |
| Trial history | Every attempt including losses, failures, retries, expired leases, cancellations and superseded results. Show which attempts counted and why. |
| Candidate detail | Hypothesis, parent, parameter change, baseline, absolute values and units, sample count, worst affected database, verification status and reproduction instructions |
| Machine comparison | Same workload, separate panels for each machine profile and local reference. Identify results reproduced on another physical host. |

Filter by date, campaign, candidate family, workload, dataset, depth,
measurement layer and machine profile. Default to the full outcome history.
Show recent regressions even when the best confirmed result is unchanged.
Use labels and signs as well as colors. Support narrow screens and a table
alternative to every chart.

## Reading the charts

Use coordinator UTC time for activity and accepted completion time for
measurements. Offer cumulative worker-hours as a second horizontal axis.
Show sample count and spread alongside each estimate. Draw separate series
when the baseline, hardware, evaluator, workload or budget changes. Annotate
the boundary. Never connect unrelated runs as one improving line.

Use the [signed improvement convention](../experiments/README.md#comparison-protocol).
Positive means better for the selected metric. Show both underlying values.
Keep bytes, GET count, estimated cost, p99, throughput, CPU and peak RAM
separate. Distinguish simulated, buffered, device, remote and SQL evidence.
A missing counter is unavailable. An invalid attempt appears on the timeline
without a performance value. A target miss and a regression are different.

For example, the [first results](../experiments/first-results.md) show 20.4%
fewer serial file bytes and 68.8% more reads in the fixed-slot compression
experiment. These belong in separate comparisons with different references.
Neither establishes a confirmed timing trend.

## Physical replication

The private pool cards show heartbeat age, current generation, completed
pairs, resource group and approved limits. A held campaign is waiting
for a stage boundary. Pause and release are separate operator decisions.
The pool rate counts verified jobs once, from the first lease to the last
accepted delivery including idle time and retries. Its task mix changes.
Use the [matched experiment](../experiments/physical-study.md#delivery-throughput)
for any claim about throughput.

The replication table groups the four-epoch comparison by workload,
primary or confirmation input, and depth within a single physical pool.
Each machine retains its own named reference and A/A band. Read the
worker and metric lines in the same order. A resolved mixed gain on
both machines is below target if either median falls short of 20%.
An inconclusive result on either machine leaves the comparison open.
A missing worker is pending while a task can still run. A terminal task
loss makes its matching cells incomplete, even if a late receipt arrives.
Keep the surviving local estimate visible. A queued retry stays pending.
A supplemental pool has its own rows. Different resolved outcomes are divergent.
These labels describe one metric at a time. Qualification requires the
complete set of controls.

Use the progress filters to inspect individual pairs. The local duration
panel, Q2, opposite control and common comparisons have independent
series. Depth 4 is diagnostic. The monitor labels the reserved panel
without exporting its seeds. UTC times on the pair charts come from
the worker for v3. Delivery history uses the coordinator clock.

## Sustained file studies

The [E6 view](../experiments/sustained-run.md) uses coordinator acceptance
order. It counts a workload and input once, including across solo and dual
blocks. The window rate excludes those blocks. Confirmations repeat each
reserved input on the second host. The contact gap uses only eligible
polls and renewals. Offline and paused workers cannot establish availability.
The live occupancy ratio counts accepted time so far. The offline audit
separates dispatch, idle and lease time. Diagnostic controls are charged
to total cost and excluded from the matched calibration savings.

Choose a local comparison and a metric. The signed plot and table retain
regressions, unresolved contrasts and earlier gains. The running best
requires a resolved gain on the selected metric within the named control,
depth, host, workload and panel. Independent replication labels compare
the two local classifications. Check the full candidate gates offline.
Peak RSS is a per-process observation. It cannot establish OS pressure.

The server projects a private in-memory backup for sustained pools and
caches completed immutable receipts for the session. Restart it after
replacing a journal. The live reader serves JSON from memory. Explicit
offline exports rebuild from scratch and write the file.

## Physical scaling

Check the tab title, page title and pool heading before interpreting
worker status. E6 and E7 can be served at the same time on different
local ports. Each describes its own journal. A stopped worker has left
that study. This tells us nothing about the computer's availability in
another study. A drained queue still needs separate offline verification.

For the [three-host experiment](../experiments/scale-run.md), select the
coordinator root as the journal. Capacity cards show the worker's local
compiler version and resource group. Distinct input counts use a fixed
ordinal per workload and seed. Repeats add measured work but leave the
coverage count unchanged. The general ledger retains the recovery job
and excluded generation. Both are outside the scaling tables.

Read the short blocks separately from six-hour windows. Marginal changes
use completed arms only. Rates include control pairs. Lease occupancy
includes the open lease through the last observation and coordinator
validation. It is not CPU utilization. A contact gap over 120 seconds
is a qualification failure. The coverage history also shows controls
in worker seconds. Select a metric for its signed local contrasts and
best resolved result. A peer comparison requires the same input,
panel, depth, candidate and local reference. All matching receipts on
other hosts are displayed. One agreeing peer cannot hide a divergent
third result. Short solo and multi-worker blocks share the same 13-pair
panel. Keep the 56-pair probes separate. Inspect the offline audit
before drawing conclusions about scaling.

## Native reader comparisons

Include a [native study](../experiments/blood/file-protocol.md) using
the same --include option as other journals. Include each physical
journal once. Results are recomputed from ordered member metrics.
A missing pair leaves the cell pending. The table shows local medians,
inclusive quartiles and the larger individual A/A tolerance. Memory
is peak process RSS. File bytes count the 8200-byte records requested
from the operating system. Cross-host agreement requires distinct host
identities, the same source group, compiler versions, study, depth and
workload, slot count and charged bytes. The two initial 76f43f0 source
digests differ only by LF versus CRLF in the verified Git tree. They
share one display group. Other pins require exact matches. Only outcomes
for displayed metrics and the scan gate are compared. An unresolved comparison on either host blocks agreement.
Compiler versions and ordinal groups may be shown locally. Keep binary
digests, host identities, raw orders and inputs private.

## PostgreSQL pressure study

The [5a monitor](../experiments/pressure-run.md#review-and-monitor)
serves independent local journals in a fixed order. The first is the
primary reference. A pending card means the monitor has no journal for
that slot. An operator can mark a missing worker unavailable by placing
an empty `unavailable` file in its local monitor directory. An actual
journal always takes precedence. Connected describes the local export.
It does not imply the machine is online. A trial lasting
longer than its reservation prompts a contact check. A disconnected
browser keeps its last snapshot and shows stale data.

Select a receipt to inspect the synchronized timeline. The slider
selects a second of scheduled lookups, completions, memory and charged
block reads. Orange shading marks each actual report interval. The
reported p99 includes schedule lag. Probe residency describes the
starting state even in the lookup-only control. High memory usage alone
cannot establish harmful interference.

The fixed-scan summary counts complete local comparisons. A conflicting
or unresolved peer prevents a claim of a replicated loss. Each local
table keeps the signed median improvement, uncertainty and A/A band.
An optional supplemental panel shares its primary host and uses separate
controls. A stopped preflight leaves its completed panels visible.
The hypothesis table summarizes eight-client results and keeps measured
hot reads separate from latency protection. The last mixed trial remains
selected after completion, with scan-only controls in the selector.
Read the recovery columns in seconds and retain censored cases.
Use the independent replay for qualification. For browser verification
run the same CLI as in [AGENTS.md](../AGENTS.md) with the 5a URL and
`lab/pressure-browser.js` after at least one instrumented mixed receipt.

## Publication boundary

The local coordinator exports only versioned, validated fields needed by
the views. Use campaign aliases, non-identifying machine labels, public
revision IDs where available, approved synthetic workload descriptions,
aggregate metrics, units, comparison metadata and reason codes. Render text
as data. Reject unexpected fields. Do not serve the checkout or raw run tree.

Keep hostnames, network addresses, usernames, absolute paths, credentials,
raw pages, traces, prompts, diffs, full logs, private revisions and reserved
workloads out of the website. A future public mirror requires a separate
reviewed export, with sensitive activity and worker details omitted. No
website action can submit work, control a worker or promote a candidate.

## Acceptance examples

Use labeled synthetic fixtures in a separate test history.

- A reference uses 100 reads. Successive verified candidates use 80 and 110.
  Show +20% then −10%, with the later loss visible beside the earlier gain.
- Throughput rises from 100 to 110 requests/s while p99 rises from 10 to
  12 ms. Show +10% throughput and −20% latency improvement. Flag the
  latency regression even though another metric improved.
- A worker disconnects, a retry succeeds and the original worker reports
  late. Show both attempts and count one result. A failed checksum creates
  a failure event and no point on the performance chart.
- A baseline changes. Keep the previous line, start a new one and show the
  overlap trial. An unknown device counter never appears as zero.
- Restart the coordinator, rebuild from history and verify identical counts.
  Break an export, verify the stale indicator and recover without losing
  history. Validate refresh, filters, keyboard access and readable mobile
  tables. Inject a private test path and confirm it never reaches the browser.

## Local task observations

Use the existing read-only status collector output with the local reader.
These options apply only to the loopback listener. A LAN listener does
not receive the task file, matrix or fleet signal. No change to the
protected status object, published edition or collector is required.

```sh
python -m lab.dashboard runs/board --port 8792 --matrix runs/matrix --signal runs/status.json --tasks runs/tasks.json
```

All three options are independent. The operator can atomically replace
the local task file with a JSON object of up to 4096 bytes. Include only
observed machines. Example of one synthetic observation:

```json
{"west":{"study":"7c.1","state":"waiting","since":1800000000,"at":1800000180,"done":72,"total":288,"wait":60,"interruptions":0}}
```

Use north, west or south, a study from 6a.1, 6b, 7c.1 or 7d, and a
state of waiting, running, paused, failed or finished. Use epoch seconds
for the start of observation and latest report. Count cumulative observed
waiting seconds and interruptions separately. Use the same unit for
completed and total work throughout a task. A stale report cannot
confirm a running job. Neither a finished task nor recorded receipts
establishes a scientific verdict. An invalid file makes its signal
unavailable. The dashboard never starts work or approves admission.

## Reviewed storage findings

The 7c.1 page keeps the [physical SQL table](../experiments/forward-units.md#sql-comparison)
separate from live journal counts. Its stock drift and signed middle half
come from all eight verified comparisons. Do not infer the result from
the color of a machine card. Local journal progress can describe a
different attempt or a rehearsal.

The [six-boot review](../experiments/quiet-window.md#validation) separates
four calibration boots from two holdouts. The [7c.3 table](../experiments/forward-confirmation.md#sql-decision)
shows both dates' control drift alongside the new signed medians and
quartiles. Six medians were negative even though all eight comparisons
passed. Keep the 7d page explicit about the [rejected release rule](decisions/0020-shadow-admission.md).
The 40.63 GiB figure is modeled cumulative traffic. The 2,856 KiB
figure covers the pages ending in one recorded batch.

Review [each handle comparison](../experiments/handle-study.md) on its
own platform. The 128 MiB selector uses the [file counters](../experiments/tier-study.md#results).
The separate capacity selector holds a [25 GiB simulated workload](../experiments/tier-study.md#fixed-workload-results)
constant. Neither selector starts a run. These figures are reviewed
aggregates in the dashboard assets. Keep them out of the public
introduction. Updating the source does not publish an edition.

## Private job observations

Use a dedicated local directory of up to 128 observations with one
writer. Point the loopback dashboard at it with `--operations`. The
collector reads a local copy of one supervisor status or the stock
restart receipt log. The operator's existing transport supplies updates.
No browser request reaches the job manager or executes a command.

```sh
python -m lab.dashboard runs/board --port 8792 --signal runs/status.json --operations runs/observations
python -m lab.operations runs/observations south 6b.1 --manager runs/job-status.json --follow
python -m lab.operations runs/observations west 7c.2 --restart runs/host.log --since 1800000000 --follow
```

Replace the example timestamp with the actual observation start in
epoch seconds. Use `--wait` only for observed queue seconds. Preserve
source timestamps on archival copies. Follow polls at five seconds
and ends at a terminal state. An unchanged file cannot renew a
heartbeat. Interrupted observations remain distinct. A receipt log
cannot establish successful replay. Manager completion describes
only a job. In particular 7d jobs describe offline checks. The first three
7d subsections show [reviewed results](../experiments/concurrent-shadow.md#native-result)
and the [live decision](decisions/0021-live-shadow-review.md).
The [scheduled follow-up](../experiments/scheduled-shadow.md#native-result)
shows a single seed per rate alongside the five-pair resource table.
The [process follow-up](../experiments/process-shadow.md) keeps seed 1001
separate from threaded seed 901. Compare the paired reference on the same
host. Keep diagnostics separate from qualification. The [live checklist](decisions/0024-endurance-admission.md)
distinguishes process coverage, timing, endurance and source eligibility.
For [7d.7](../experiments/transaction-seal.md) embed only the reviewed
numeric projection from `lab.continuous --summary` in the protected
dashboard. Select a metric and inspect a minute. Show the stage mean
and worst second, the first failure and the excluded drain. Limit the
last minute to measured seconds. Maxima across metrics
can come from different seconds. The occupied-slot chart samples at
reservation. The stage budget also includes the atomic high-water mark.
Never infer completion from a running machine card.
Reconciled runs can include refused requests. Never count them as
successful live comparisons.

For [7d.8b](../experiments/reader-help.md#confirmation-result) copy only
reviewed aggregate counts into the private edition. Reproduce the five
time cuts with `lab.assist_result --timeline` on the same ledger as the
decision. Count issued pages at reservation start, publications and
refusals immediately before publication, and returns at completion.
The 512-page capacity applies to concurrent reservations. Cumulative
counts may exceed it. Keep event histories and worker identities private.
The stage selector continues to show the preceding endurance study.

The machine cards show the latest observation. The ETA extrapolates
elapsed time minus known waits once two units complete. It assumes
a constant rate, has low confidence and is hidden on stale data.
The history lists observed disk footprint and logical file traffic in
MiB when supplied by the controller from checked reports. It does
not estimate OS or device I/O. Invalid records make the panel
unavailable. The local signal and history endpoints are unavailable
on LAN and split-edition listeners. Keep raw records outside Git.

### Private job cards

Set an optional per-node file path under `jobs` in the private collector
settings. Use JSON null for an empty slot. For a registered 7c.2b
capture, project the current report separately from the local history.

```sh
python -m lab.operations runs/observations west 7c.2b --restart runs/host.log --since 1800000000 --signal runs/west.json
```

Supply the actual start time in Unix seconds. Add `--wait` only for
observed seconds. Use `--cause` only for a verified category such as
`build`, `activity` or `cpu`. A stale running report makes current job
availability unknown. The collector accepts only bounded counts, phase,
state, timing and a fixed reason code. Keep node identity in the
collector mapping. Raw receipt files, process identity, device counters
and paths stay local. A recorded capture still needs independent review.
