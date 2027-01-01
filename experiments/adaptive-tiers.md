# 6b.1 · Online admission under fixed budgets

## Registration

[6b](tier-study.md#fixed-workload-results) exposed opposite outcomes
for streaming and repeating scans. Test whether a bounded online
history can protect hot traffic without losing all repeat benefits.
No access to future requests, pass counts, generator labels or tenant
popularity. Compare LRU, bypass of declared scans, second touch and
one adaptive rule. LRU admits every request. Bypass skips declared
scans. Second touch requires history for declared scans. The adaptive
rule admits point reads and permits scan fills after observing reuse
of a recent scan group in the same tenant. Expire permission after
a fixed number of consecutive scan misses in history. Do not tune on
validation. Include false declarations and independent hot working sets.

Model 64-page groups, 8 KiB pages. Hold the population fixed at 1 GiB
of point data and a 24 GiB scan. Include a one-pass scan, a repeated
scan, a rotating scan that changes direction or range, and two competing
tenants including a small tenant. Use calibration seed 54 and holdout
seeds 55 to 59. Keep the same offers for every policy. Run nominal RAM
budgets 128, 512, 1024, 2048, 4096, 8192 and 16384 MiB with zero or
twice as much disk. Also fix total capacity at 12 GiB and split RAM
and disk 2/10, 4/8 and 8/4. Deduct payload metadata, history and
scratch. Bound state per tenant. Count reads per tenant, repeated
copies, evictions, writes, write amplification and classification
mistakes. Verify tiny traces independently. Cap each invocation at
15 minutes. Keep two deterministic replays. No OS or device claim.

Use two source-cost sensitivities, 1 and 4 units per source MiB.
Charge one unit per cache MiB read or written. These model relative
costs only. To consider a policy change require at least 5% lower
median cost against the best fixed strategy over the full fixed mix,
no higher hot-tenant source traffic, and no workload more than 5%
worse than that strategy at either price. Report failures and regret
against each workload's best fixed arm. This cannot promote a policy.

Register physical workload, minimum free memory, file limits, maximum
logical writes per SSD and deadlines separately before file runs.
Use a local synthetic immutable source larger than cache capacity.
Separate application calls from OS residency and device traffic.
Do not reset host caches or allocate modeled budgets under pressure.
