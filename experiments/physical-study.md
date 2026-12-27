# E3 and 4e | physical replication protocol

Frozen before new measurement. See the [earlier result](reuse-results.md),
[ARM64 check](reuse-screening.md#independent-arm64-replay) and
[paired rules](README.md#comparison-protocol). All data are synthetic.

## Delivery plan

1. Measure process resources on native macOS and identify which
   reader structures contribute to the observed 16-byte difference.
   Retain actual sizes. Check both the current and peak RSS probes.
2. Keep the existing private pull service, local allowlist, authenticated
   receipts and separate physical groups. Make onboarding repeatable.
   Rehearse on loopback. Perform the [physical exercise](../docs/private-pool.md#physical-acceptance-exercise)
   on a PC and a separate ARM64 computer. Verify the original outbox
   digest after acceptance on the other group. Keep E1 offline.
3. Add a bounded paired campaign for the frozen policies. Reuse E5
   serial predictions and epoch members. Do not distribute adaptive
   code or change its selection history. Verify calibration and each
   attempt before importing a complete receipt.
4. Report signed paired changes per host and show agreement, disagreement
   and unresolved cells separately in the read-only monitor. Reconcile
   history offline. No automatic promotion.

## Constraints

One timed process at a time per physical computer. Windows and WSL2
share a slot. Use separate clean native checkouts on the same revision,
locked release binaries, private local disk and UTC. No system power,
firewall, startup or shared database changes. No credentials in Git,
URLs, chat, logs or command arguments. Keep the coordinator on private
IPv4 and the website on loopback. Stop before a sleep or environment
change when possible. Flag gaps, lost leases and delayed receipts.
Record load, power and thermal observations only where trustworthy.

Maximum per host including the pilot is 86,400 occupied seconds,
1,468,800 lane seconds, 2,048 MiB worker RSS and 16 GiB artifact storage.
Use smaller configured envelopes with space for journals, setup, retries
and checks. Target roughly 40% investigation, 35% replication, 15%
calibration and 10% recovery. These are planning shares. Stop at
completion, exhausted allowance, unsafe conditions, invalid answers
or loss of an essential control. No refills on restart.

## Registered questions

- H1. On fresh mixed, second-4096-8 saves file bytes on each host.
  Report whether the 20% target also holds on each.
- H2. Repeat recovers B hits and reduces file bytes relative to Q2.
  Report A and B separately against identical local controls.
- H3. A alone at depth 16 repeats the observed p99 penalty. Require
  a resolved regression before calling it reproducible.
- H4. The control transition explains the large relative gain around
  2,176 pages. Examine absolute A/B reads for LRU and CLOCK separately
  and for the candidate at fixed and calibrated references.
- H5. Test whether depth 16 noise changes with duration or environment.
  Keep WSL2 evidence historical. OS, hardware and ISA change together.
- H6. Test completed work per wall hour on both groups against the
  same work scheduled serially. Report worker hours, costs of dispatch,
  retries and invalid work. Count a job only once. Keep simultaneous
  validation of the same hypothesis separate from new coverage.

## Matched inputs

Freeze the original reader, publication path, small profile and 32 MiB
file cache. Simulate 16, 24 and 32 MiB first. Reproduce independently
with LRU, CLOCK, Q2 and second-4096-8. Include direct reads on mixed.
Use 2047, 2048 (repeat), 2049, 2064, 2080, 2096, 2112, 2128, 2144,
2160 and 2176 pages. Include below, at and above LRU capacity.
File probes around the transition use 2049, 2112 and 2176 pages,
fixed controls and local calibration. All development cases use
fresh seed 710061. Include mixed, repeat, alternate, alone, uniform,
shift-during, shift-after, overlap and partial. Reserve 710081 mixed,
710093 repeat and 710117 alone for confirmation after the primary
panel. Retire those inputs after use. Seed 42 is historical or diagnostic.

Use local LRU A/A on mixed at 1, 4 and 16 epochs, primary depths 1
and 16 and diagnostic depth 4. Rotate lengths. For the common panel
use four complete epochs per member. Include a separate locally
selected mixed panel using the shortest duration meeting 3% rate and
5% tail bands or the smallest worst normalized band. Report coincident
lengths explicitly. Keep instrumentation outside scored pairs. Use
three alternating LRU/CLOCK calibration pairs and independent A/A
before each comparison. Freeze at least five alternating pairs before
dispatch. Raw levels, IQR and bands stay local to each reference.

## Delivery throughput

H6 uses five blocks of four small-profile simulation seeds per worker.
Use disjoint inputs for the two workers. Schedule the same two batches
serially and concurrently within each block, alternating which mode goes
first. Keep dispatch, idle polling between serial claims and delivery in
the elapsed interval from first grant to last acceptance. Require actual
overlap in the concurrent mode. Report paired per-block differences,
inclusive quartiles, totals, reservations and retries. This is a queue
capacity check with no A/A timing qualification or engine speed claim.
Dispatch only after both workers have enrolled. Hold confirmation until
the full primary file panel has passed verification on both computers.

## Addendum after the ARM64 confirmation lease expired

Registered before any replacement input was run. All 24 primary
campaigns and all 20 matched batches were accepted. The first laptop
confirmation lease expired with zero pairs reported. Preserve the
failed campaign and charge all 2,700 seconds, 45,900 lane seconds, 70
attempts and 640 MiB. Never accept its original measurement. Retire
710081 on both hosts and retain the desktop result separately.

The original fixed run ends incomplete. Once the affected physical
group is clear of its old deadline and the operator confirms the
worker is awake, the two unstarted confirmation definitions may run
as a separately released continuation. Keep the same original
revision, enrollment, inputs, worker, limits, and journal. Do not
advance the failed task or release any new primary study.

Predeclare a single supplemental mixed comparison on **both** hosts
with fresh input 710131 on a common pinned release and a distinct
pool. Keep the original confirmation protocol, five pairs per
contrast, depths 1 and 16 and four epochs. No retuning, no automatic
retry, no selection from the results. Keep this comparison separate
from the interrupted input. A second loss leaves confirmation open.
The extra reservation is 640 MiB, 2,700 seconds and 45,900 lane seconds
per host. Cumulative artifact reservations including the pilot, the
lost lease and all intended work are at most 15,680 MiB per host.
Do not start this comparison on a sleeping or fenced worker.

## Interpretation

A positive change indicates improvement. Use the existing inclusive
IQR rule, exact serial reads, complete work, zero errors and a ten-second
limit per scan. Require at least 20% fewer mixed file bytes and at most
5% loss on other byte cells, A rate and A p99. Never qualify incomplete
or uncertain primary results. Report consistent subthreshold improvement
separately. Never pool raw timings or infer physical I/O savings.
