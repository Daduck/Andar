# 0016 · Keep PostgreSQL range tracing diagnostic

Status: accepted for the synthetic 19.0 fixture. Updates the open 7b
question in [0015](0015-offline-pages.md).

## Decision

Close 7b for the [declared workload](../../experiments/observer-study.md).
Use storage manager calls for explicit synchronous reads and prefetch.
For asynchronous handles record staging and the result after shared
completion processing. A synchronous I/O method can still use the
handle path. The completing process may differ from the requester.
Reconcile block counts against the executor after separating planning.
Keep the stock counter trials as independent controls.

The [results](../../experiments/observer-results.md) explain all declared
cold ranges and preserve zero-read warm passes. The observer did not
meet the original timing gate. The updated decision below addresses
7c for the qualified build only. Continue to let PostgreSQL own
all live reads, writes, transaction visibility and recovery.

## Alternatives and next decision

[Longer stock controls](../../experiments/observer-quiet-results.md)
failed qualification. The last 56 of 64 scans produced only shared hits.
Retain the hold. Require sustained observed work in a new timing protocol
before comparing another capture method.

The [binary diagnostic](../../experiments/observer-binary.md#result)
matched all recorded requests and outcomes. Concurrent ticket allocation
and file order differed in the worker path. Use tickets only to detect
loss. Keep append order for replay. The correctness result supplies
no timing evidence.

The [7b.2 control](../../experiments/observer-exposure-results.md)
restored sustained reads. Six of 24 stock pairs still failed and the
2 MiB profiles used only single-page reads at both configured limits.
Retain the hold. Require observed multi-page requests in the intended
wide workload before another timing study.

The [width study](../../experiments/observer-widths.md) rejected all
four buffer sizes for 400,000 rows. With one million rows and 16 MiB
of shared buffers, every measured wide scan exercised combined requests.
The maximum observed length was three pages despite a sixteen-page
limit. Use this fixture for the next stock-only comparison. Require
per-scan agreement with the untimed reference in addition to the
original stability criteria. Never describe these results as sustained
128 KiB reads or evidence for forwarding.

The [guest control](../../experiments/observer-guest-results.md)
matched every measured scan. Four pairs exceeded 5% and overlap at
the start of timing remains uncertain. Two sync pairs showed a shift
throughout the run. Keep the original thresholds. The [untimed sequence
check](../../experiments/observer-guest-results.md#untimed-sequence-result)
found that all 128 repeated stream scans lost exposure without a restart.
Retain separate starts and check host activity around each member.

The [guarded control](../../experiments/observer-activity.md#result)
matched all 144 host receipts and all 1,536 measured scans. Five pairs
still exceeded 5%. Retain the checks as admission evidence only. Keep
the cost study and forwarding blocked. A short gap between samples
does not establish why a backend or worker spent time waiting.

The [scheduling diagnostic](../../experiments/observer-scheduling.md#rejected-run)
lost complete worker coverage when two blocks gained workers. Preserve
the rejection. The three pairs over 5% had intact worker sets and higher
backend CPU time in the slower member. Guest queue time moved in the
opposite direction. Keep the CPU and queue counters separate, include
early scans and leave the server's worker settings unchanged. A new task
needs its own evidence before its contribution can be counted.

The [eight-scan diagnostic](../../experiments/observer-groups.md#result)
preserved the read profiles and identified four new workers during
timing. Keep separate first-sighting counters and subsequent deltas.
Neither affected pair failed. Only one of four failures concentrated
half the slowdown in scans 1–8. Keep the full sequence and default
worker scaling. Changing either would change the experiment without
addressing the three synchronous failures. Keep forwarding blocked.

The [CPU study](../../experiments/observer-cpu.md#result) exposed
an ambiguity at 10 ms resolution. A worker first seen at scan 16
had the same start tick as the close of the scan 8 snapshot.
Treating equality as a later start could assign CPU to the wrong
interval. Keep strict rejection. Only an offline rejected report
may retain that first lifetime reading with an unknown start offset.
Require the independent reader to reproduce the rejection. Account
for backend and worker CPU separately and keep the original SQL gate.

The [untimed limit study](../../experiments/observer-limits.md#result)
repeated the identity census and held the client until a later tick.
All 240 snapshots agreed and 11 new workers were observed. Adopt
this check for untimed diagnostics only. A worker can start during
the pause and a short-lived process can escape both observations.
Keep rejecting ambiguous evidence. The extra pause changes the
workload, so do not import it into SQL timing or infer a new read
limit from the observed CPU changes. Phase 7c remains blocked.

The [four-limit study](../../experiments/observer-reads.md#result)
shows why the replay model must distinguish request order and
overlap. Identical ordered ranges at 24 and 128 KiB had different
numbers of open requests in the trace and different stock CPU
costs. Keep begin and completion records together. Do not assign
a constant CPU cost per request, infer device parallelism from
append order or treat a configured limit as an observed read size.
Process counters belong to the entire interval, including newly
observed workers. Keep backend and worker contributions separate.

The [single-I/O control](../../experiments/observer-reads.md#control-result)
also rules out using observed overlap as a sufficient predictor.
All eight stock CPU increases persisted with zero overlap in the
matched reference. A read may finish before the backend needs it
even when no other request is open. Require separate evidence of
backend waits before attributing the difference to coordination.
Neither switch counts nor a completed request prove that wait.

The [wait probes](../../experiments/observer-waits.md#cold-switch-results)
distinguish a decision to wait, a signal and a voluntary switch inside
the read call. Retain all three. Per-call sampling can alter readiness,
so keep it outside scheduled CPU comparisons. At fixed shared memory
the [connection ceiling](../../experiments/observer-waits.md#connection-limit-result)
moved the boundary for early submission with one active client.
Record both shared buffers and the configured connection ceiling in
future controls. Check actual range sizes and submission positions
before attributing an effect to the configured read limit.
The [fixed-width intervention](../../experiments/observer-waits.md#fixed-width-intervention-result)
supports a coordination cost. Its change to scheduling and its
instrumentation prevent assigning a CPU percentage to stock waits.
Keep the stock repeatability and observer cost gates unchanged.

The [memory study](../../experiments/observer-memory.md#fixed-limit-sql-result)
also rules out using a configured read limit as a proxy for actual
request size. Fix shared buffers and the connection ceiling in future
observer comparisons. Verify both the actual ranges and per-query
heap reads versus hits before attributing a change to the observer.
A larger budget changed read submission even under forced eviction.
All six stock SQL comparisons exceeded the noise limit on at least
one identical-setting pair. [Later scans](../../experiments/observer-memory.md#do-the-first-eight-scans-explain-the-drift)
still showed substantial drift. Keep the full block and the 5% rule.
Do not infer a production memory setting or authorize forwarding.

The [split guest](../../experiments/observer-placement.md#split-stock-result)
qualified one specific stock matrix for [A2 timing](../../experiments/observer-cost.md).
The [larger fixture](../../experiments/observer-placement.md#two-million-rows)
passed the retained comparison only. Keep the virtual CPU masks and
host checks as part of the workload. Do not generalize the noise bound
to other workloads or discard an early outlier. A2 uses reservation
order with separate publication checks after shutdown.
[Offline byte comparisons](../../experiments/observer-transport.md#frozen-replay-result)
exercise a separate reader against a clean export. Only comparison
with bytes actually supplied by PostgreSQL can establish live coverage.

* Backend counters and resident sets miss identities, ordering or
  outcomes. One record at submission cannot distinguish a successful
  read from a short completion, error or cancellation.
* A diagnostic record per event is easy to audit. Logging overhead,
  plan activity and scheduler noise make it unsuitable for ranking
  implementations in this study. Do not subtract a fixed correction.
* Next compare a lower-cost capture method against the same stock
  server in a separately registered test. Keep explicit loss accounting,
  fault controls and coverage. First require a stable stock comparison.
  Retain the original thresholds. Do not use a partial trace to infer
  complete coverage. If stability or cost still fails, defer forwarding.
* Cache replay on a tiny heap establishes a correctness control.
  Require a larger working set and equal total memory before proposing
  a second cache. The [5c portable file check](../../experiments/io-results.md)
  leaves physical device attribution open.

## Fixed settings decision

The [initial A2 study](../../experiments/observer-cost.md#initial-cost-result)
missed the gate in both synchronous 8 KiB comparisons. A separate
[fixed settings build](../../experiments/observer-cost.md#fixed-settings-result)
met all eight limits. Qualify that exact build, isolated guest,
workload and resource envelope for [7c](../../experiments/observer-forward.md).
No result transfers to other placements, configurations or servers.

Forward copies of published metadata asynchronously from the bounded
trace file to a private echo peer. This keeps peer failure and back
pressure outside the PostgreSQL completion critical section. Check
contiguous publication with acquire loads before reading a slot.
The alternative of a blocking socket inside the callback could delay
other readers and tie SQL progress to a second process. An offline
drain alone could hide a peer that cannot keep up.

The [source review](../../experiments/forwarding.md#where-the-bytes-are-available)
also rules out reading page bytes at the existing end event. Keep
7d closed until forwarding meets its own controls. No live byte
substitution or data service is authorized by this decision.

## Forwarding decision

[Both series stopped](../../experiments/observer-forward.md#decision-after-the-replacement)
under the host activity rules. Retain the accounting and failure
isolation evidence from the first series. There is no complete
cost comparison. Do not combine clean fragments, drop a configuration
or extend the trial. A new registration must preserve the complete
matrix and the stock, cost and household gates.

The [publication control](../../experiments/observer-publication.md)
also recovered a previous SQL value at the same address with
different bytes. A controlled writer can reject stale replies by
advancing the publication epoch. Unknown writers remain unresolved.
Hold live shadow reads pending a qualified pass-through decision.

## Shorter admission windows

Use [four independently scheduled configurations](../../experiments/forward-units.md)
for the next trial. Releasing the host between configurations limits
how much work is lost to desktop activity. It also introduces separate
boots, so keep each stock pair, comparison order and reference check
within one boot. Do not compare absolute times across boots. Record
host provenance separately from the private guest identifiers.
Require the whole matrix for a decision. A complete unit cannot be
replaced on the basis of its timing. Live 7d remains on hold.

## Decision after the physical matrix

[Four verified boots](../../experiments/forward-units.md#physical-result)
established transport coverage. The cold synchronous 8 KiB stock
control drifted by 14.13%, above 5%. The other seven cost comparisons
cannot compensate for it. Keep 7d blocked. No live byte hook, fallback
adapter or PostgreSQL storage change is authorized by this study.

Retain the four-unit procedure for isolating admission. Investigate
stock stability separately. Excluding the first eight scans would
discard only a quarter of the observed control difference. Repeating
just this cell or relaxing its threshold would select on the outcome.
Require a fresh registered matrix after any change and a separate
decision before live comparison.

## After the stock stop

[7c.2](../../experiments/restart-study.md#physical-stop) ended on its
second refusal in one calibration slot. No setting qualified. A valid
next study must distinguish competing host work from SQL variation,
reproduce a locked choice on both reviewers and pass every required
holdout before registration of 7c.3. Never count earlier units toward
a new matrix.

Keep four configurations, eight comparisons, 96 members, 3,072 timed
queries, 1,280 instrumented scans and 288 matching host receipts.
Require identical work, correct answers, independent replay and all
eight verdicts with at most 5% control drift, median at least -5% and
lower quartile at least -10%. Only a separate decision after that
gate could allow shadow comparison. [Synthetic session tests](../../experiments/forwarding.md#offline-fault-result)
exercise attribution and failure handling without establishing live
eligibility.

## After the locked validation

[All required holdout pairs passed](../../experiments/quiet-window.md#validation).
Apply the selected two-second pause to both sides of every pair
in [7c.3](../../experiments/forward-confirmation.md). This preserves
the comparison order and separates startup from the SQL clock.
The earlier synchronous control failure still counts against its
own matrix. A single substitution or reuse of the other seven
results would mix two schedules. Require all eight fresh comparisons
and keep live bytes disabled pending a separate decision.

## Metadata qualification

[7c.3](../../experiments/forward-confirmation.md#physical-result)
passed all eight registered gates on four fresh boots. Accept the
metadata-only pass-through on that exact fixture with schedule B.
Keep all earlier verdicts. Treat the two positive worker-8 medians
as scheduling observations. No storage path was replaced. Evaluate
page copying and generation invalidation separately.

[0020](0020-shadow-admission.md) records the separate decision on
live shadow reads after the full metadata pass.
