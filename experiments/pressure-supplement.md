# 5a | Supplemental load and parallelism checks

Freeze these two Windows diagnostics after the primary schedule on this
host. Keep the primary results, calibration and receipt chain intact.
Use the remaining diagnostic allocation, at most three active hours and
512 MiB of journals within the original limits. Carry forward all costs.
Use a separate directory for this schedule and the same image, serial
host lock, preflight, verification, exposure and exclusion rules. Stop
on a failed gate. Do not select a new rate after seeing the results.

1. With four CPU equivalents, two parallel workers may shorten the scan
   but consume additional CPU at the expense of lookups. Keep the original
   pressure case with eight clients at 2,000/s. Compare fixed mixed stock
   with only `max_parallel_workers_per_gather` changed to two. Require a
   parallel sequential plan and two launched workers at the plan probe.
   Count parallel workers sampled during measurement separately. Use
   five mixed A/A pairs (62000–62004) and five alternating pairs
   (62100–62104).
2. A single client closer to saturation may amplify a scan penalty.
   Quadruple the pressure case to 8,000/s for both sides. Check one
   preflight pair (62200), five lookup-only A/A pairs (62300–62304) and
   five alternating lookup-only versus fixed pairs (62400–62404).
   Use the same relative preflight throughput requirement, schedule lag
   bound and completion checks. This tests higher utilization without
   estimating the maximum sustainable rate.

Use the [primary rules](pressure-study.md#decisions) independently in
each panel. This one-host diagnostic cannot qualify replication, change
a primary verdict or select a default.

```sh
python -u -m lab.pressure run runs/extra --diagnostics
python -m lab.pressure verify runs/extra
python -m lab.sql_monitor export runs/extra > runs/extra.json
```

Supply `--diagnostics` again when resuming. For a separate panel
on the same status page, append `--supplement runs/extra` to the primary
monitor command. It checks the original host and keeps the comparisons
separate. The table formatter requires a finished schedule. For a stopped
supplement inspect the completed comparisons and exclusions in the JSON.
