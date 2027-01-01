# 7c · Live pass-through of range metadata

## Registered comparison

Use only the [qualified fixed settings build](observer-cost.md#fixed-settings-result)
with the pinned packet, stock server, guest placement and resource
limits from [7b.2](observer-cost.md#before-timing). Hypothesis:
a separate forwarder can copy published events to a private peer
while the database is running without exceeding the same total
overhead limit. PostgreSQL still reads every page. This is a
pass-through of requests and completions, with no substitution of
data, change in SQL authority or synchronous peer dependency.

Keep the one-million-row fixture, all eight comparisons, three
receipts per member, alternating order and both complete replays.
Require a fresh untimed correctness and width pass before timing.
Include both relay processes in the same 512 MiB and two-CPU
container as the server. Keep the 900 second and 128 MiB limits
per cell. One full series. Allow one complete replacement after
external interruption only. Retain every failure. No individual
retries. Do not mix the results with observer-only timing.

## Peer and accounting

Forward a contiguous prefix of published A2 slots in ticket order
over a private Unix socket pair. Use the existing immutable 64-byte
record as the wire representation. Limit each packet to 256 slots
and one outstanding echo. Verify every echoed byte before advancing.
No extra writer, named socket, network endpoint or change to the
database executable. Count input and returned bytes, batches, peak
sampled backlog, relay and peer CPU. Measure the copy into each
packet and the send-to-echo interval separately. Report queue
residence from the first observation of a pending ticket until its
echo. This excludes the time to notice publication. Do not call it
per-page latency.

Require the relay to start before the first prepared statement.
At the end of the SQL session, before stopping the server, require
the last answer to be accounted for. Measure how much was pending
at the end. Require evidence of live progress in each measured scan,
not just a drain at shutdown. Reconcile slot counts including phase
markers, the complete trace and the original page and scheduling
checks. Treat any hole, missing or duplicate ticket, mismatched echo,
missing progress, unclassified request or incomplete transcript as
a failure. Do not infer successful forwarding from correct SQL alone.

Exercise peer refusal, a bounded delay, termination and an incorrect
echo outside timing. Require a correct SQL result and a subsequent
successful query even if the relay fails. Check these on the same
isolated fixture. Verify that delayed service is visible in the queue
counters. Require all failure controls and both independent offline
checks. Use all original noise, median and lower-quartile thresholds.
A failure holds 7d. No observation authorizes serving data.

## Batching before timing

An untimed worker 128 KiB smoke test at `3c890c7` passed both
32-scan progress checks. It sent 88,459 stream slots in 52,676
messages and 100,385 cold slots in 61,127 messages. Delay, refusal,
peer exit and an incorrect echo left the sum and retry intact.
The relay sent mostly tiny packets whenever the writer stayed just
ahead of it. Do not rank the SQL paths from this probe.

Before timing, test coalescing in the relay only. When the observed
backlog is below 256 and the stream is still open, allow up to one
millisecond of requested sleep for new arrivals. Do not delay a full
packet or the end drain. This is a requested sleep, not a deadline.
Require live progress in both profiles and fewer than one packet per
ten records in that same controller smoke test. Keep the 256-slot
maximum, full echo check, timing criteria and all failure cases.

The coalesced smoke at `cf2fa28` sent the same slot counts in
3,262 and 3,693 messages. Both decoders confirmed progress in
all 64 scans. Both final drains had zero outstanding slots.
All four controls passed with the relay gone before retry on
failure and a 30.186 ms longest echo for the delay. Freeze this
executable for the comparison. Build on x86-64 Ubuntu 24.04 with
GCC 13.3.0 and dynamically linked system glibc 2.39 using
`gcc -std=c11 -O2 -Wall -Wextra -Werror bench/observer/relay.c -o runs/relay`.
Its SHA-256 is `6442e79eecda052ca65e92aae75f925906c4b22803c56000bc48281ed3f231ee`.
Use `lab.range_cost --fixed --forward` with the additional verified
7b.2 report and recount as `qualified.json` and `qualified-check.json`.
Supply `--relay runs/relay` only at capture. Replay without the executable.

## Interrupted series

Revision `3a0acf5` passed the untimed checks. After 72 members,
the host rejected the opening request of the first worker 128 KiB
member as busy. The transcript contained 216 clear receipts and
one refusal, with 987 samples and a largest gap of 296 ms.
The controller verified all eight completed journal hashes and
the partial bundle
`2406601a1aaba080e533f6ad499fb43fe3ba8d909c48aa5ad6e641eac2506ff7`.
There was no pending report. Exclude the entire series. Use the
one allowed replacement from the first prerequisite with the
identical code, packet and supervision.

## Decision after the replacement

The replacement used the identical revision and packet. The host
reported desktop activity at the end of the sixth member of the
last cell. The 234 local log entries show 77 complete members and
one rejected end, 1,129 samples and a largest gap of 313 ms.
The job exited with an admission error. The connection dropped
during retrieval. At the time of review the second archive was incomplete on the
controller and the second host log was provisional. Neither series produced a qualifying report.

The first archive supports a narrower **transport check**. At
`a2143ee` the controller and ARM64 verifier reproduced the same
counts on all three sealed cells. The refusal, peer exit, incorrect
echo and delay controls passed. Two packet parsers found live progress
in all 960 instrumented scans in those cells. The 30 streams sent
6,603,280 records in 47,207 packets. No records remained at the
finish markers. This excludes the worker 128 KiB cell. It provides
no overhead estimate. The LF-terminated diagnostic SHA-256 was
`a2acafd6b84c8c9d45e3aa32b0d31442924af793fe0e809b6d94210f22a44f2e`.

For an interrupted capture with a verified archive, use
`python -m lab.forward_stop runs/trial runs/prior runs/host.log`
with the external log. The diagnostic requires an actual refusal
and the exact prefix of closed journals. It does not evaluate
costs. For complete results only, the separate
`python -m bench.observer.forward_groups runs/review-a.json`
summarizes packet totals, maximum observed backlog and residence
and median process CPU by profile. Relay and peer CPU span their
full lifetimes, including preparation and drain.

The registered attempts are exhausted. The cost decision is
**inconclusive**. Keep live 7d blocked. No combined series, retries
of individual pairs or threshold changes. A future study could
register each method and width as an independent unit before
measurement. Require the exact same host and pinned builds, a
fresh prerequisite check on every boot, all 96 members and all
288 clear receipts across four complete units. Specify the
interruption budget before capture and keep every complete outcome
regardless of sign. This proposal is separate from the present
registration. Do not reuse any of its partial data.

The [four-unit registration](forward-units.md) implements this
follow-up. It starts with no credited measurements.

## Replacement recovered

The controller retained the partial transfer and retrieved the complete
135,430,886-byte archive separately. Both the external host transcript
and guest log matched their remote hashes. The archive matched its
remote hash and the guest bundle SHA-256
`49ca7f1da9215f4e3d809323cc51a0d7f7327b6060a19080549cc0e17578f730`.

The transport-only recount confirmed desktop activity after 77 complete
members, 1,129 samples, a 313 ms maximum gap and no pending cost report.
Both parsers agreed on 960 live scans in the three sealed cells, with
6,603,280 records in 47,381 batches and zero pending. Exclude the
unsealed cell and the entire attempt from timing. No count enters 7c.1.
