# 7b.2 · Admission around each stock member

The [previous guest study](observer-guest-results.md#limits) left an
eight-second ambiguity near the first measurement. Hypothesis before
new timing: a synchronous host check bracketing each SQL block, with
samples during the block, can detect competing jobs missed by an
independent poll. The timing hypothesis remains that every pair of
identical stock runs agrees within 5%.

## Fixed schedule

Use the [million-row guest protocol](observer-widths.md#independent-guest-control)
including a same-boot width qualification, independent recount, pinned
packet, separate server starts and two full offline replays. Use the same
four cells in order, two profiles, three pairs, one warmup, 32 scans per
member, two CPUs, 512 MiB, 900 seconds and 128 MiB of output per cell.
One dedicated idle x86-64 guest may supply the 24 pairs. Use the ARM64
host for verification. Keep the earlier diagnostic and all rejected
attempts. Do not retry unfavorable pairs or launch candidate timing.

## Host evidence

Keep the existing household admission and job supervisor. Before the
server start, immediately before submitting each SQL block, and after
the client returns, require an ordered reply from the physical host.
Use the existing process pipes and pinned SSH connection. No listening
port, container network, shared filesystem or clock alignment is needed.
Check desktop inactivity and the declared competing process list.
Use a monotonic clock to measure sample gaps and record CPU scheduling
pressure alongside the decision. Target 150 ms between samples while
a member is open. Reject a gap over 500 ms, a missing or late reply
(two seconds), an unknown reading or any observed competition.
Do not allow a later clear reading to erase an earlier rejection.
Keep the host log and partial output. Never promote partial reports.

Exercise the refusal paths with synthetic cases first. Require all
48 members, matching host and guest receipts, exact per-scan agreement,
exposure and the original 5% rule. Monitor overhead, unlisted jobs and
short bursts between samples remain limitations. The check cannot
prove that a machine was otherwise idle or explain timing variation.
