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
