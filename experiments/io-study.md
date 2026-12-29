# 5c · Linux read accounting

## Question and limits

Does the Linux guest cache hide the cost of the v1 record layout? On a
fixed warm pass expect fewer charged guest storage bytes with buffered
reads when the working set fits. Expect a smaller advantage or a loss
under a tight cap. Direct requests can amplify bytes even without
prefetch. The primary metric is the process read_bytes delta, lower is
better. Cross-check cgroup v2 io.stat separately. Both are guest counters.
Record the host device value as unavailable without isolated attribution.
No timing claim, policy selection, new format or SQL inference.

## Frozen comparison

* Create a fresh immutable v1 snapshot per cap, generation 59001,
  4,096 pages per half. Check every payload via the stock reader before
  comparison. Also verify the exact file digest with a native portable
  generator. Check ARM64 on eligible independent hardware when available.
* Run only on an isolated Linux volume in a disposable local container,
  no network or host data mounts. Use the existing pinned image, two
  CPUs, 48 or 160 MiB cgroup memory, zero swap. Keep the 64 MiB payload
  and all other settings identical. Never flush a host cache.
* Compare buffered (reference) and Linux O_DIRECT using exactly the
  same 4 KiB aligned envelope around every 8,200-byte record. Use statx
  on the actual file before direct access. Check a deliberately invalid
  request is rejected. Unsupported geometry or silent fallback is
  inconclusive. Keep a buffered-only path. Check the last short read
  against exact EOF. Validate all 8,192 payload bytes and record checks.
  This isolates file access. The ordinary reader still requests 8,200
  bytes and the existing CLI direct label still means buffered.
* Closed loop at depths 1 and 16. Each pass covers all 8,192 records
  once. Assign consecutive groups to lanes by lane index. Compare a
  circular scan (stride 1) and a permutation (stride 4051), starting
  at seed modulo 8192. Warm with one full buffered pass before **each**
  measured pass, including direct. No application cache. Measure at
  pass boundaries only. Before candidates run a buffered A/A pair per
  cell at 59000. Use seeds 59001–59005, buffered first for odd seeds.
  Thread ordering is free within a pass. Do not compare raw time.
* Report raw paired deltas, median, inclusive quartiles, A/A noise,
  charged bytes, requested bytes and coverage. A zero baseline has no
  percentage. Use absolute differences. No positive finding unless
  complete, nonzero median difference greater than A/A variation and
  IQR excluding zero with consistent direction across the two counters.
  An O_DIRECT arm with less charged traffic than payload requires review.
  Preserve all exceptions. No reruns of valid cells.
* One foreground job. Limit to 15 minutes per cap, 1 GiB temporary
  storage per container and 32 MiB evidence. Fail on OOM or swap.
  Keep cap events and unsupported counters explicit.

## Independent PostgreSQL work

7a may run without 5c qualification. Use only a fresh pinned PostgreSQL
19.0 container, network disabled, two CPUs, 512 MiB, zero swap, five
minutes and at most 64 MiB exported. Generate 50,000 rows with one
integer primary key and a deterministic integer value. Verify exact
point and aggregate results. Record a cold and warm lookup and scan
with plans and buffer counts after restarting the disposable server.
These counters only characterize SQL visibility for 7b. Do not infer
a block trace or adapter overhead.

After a clean shutdown verify the cluster checksums and export only
the fixture heap, primary index and their present forks, including
the map from filenames to relations. Keep cluster identity and block
size. Pin the export digest before packing pages into v1. Preserve all
pages and explicitly record padding. Compare every page byte for byte
to the exact frozen export after creation and reopening independently.
Reject mutation, wrong generation, missing or surplus data and truncation.
Repeat on a second disposable cluster. Physical bytes may differ across
generations. No live file access, client redirection or write path.
