# 7b follow-up · Prepare the plan before sampling

At `e6df475` all eight cold [intervals](visibility-study.md) disagreed
with root execution reads. For sync and worker, point had 26 backend
blocks vs 3 execution and 14 planning. Scan had 242 vs 222 and 11.
Both leave a residual of nine even after adding planning blocks.

Hypothesis: planning once in the same backend before the first interval
reduces the gap without executing the query. Use PREPARE without
parameters and EXPLAIN EXECUTE without ANALYZE. Then measure EXPLAIN
ANALYZE EXECUTE three times. Retain every other setting, workload,
sampling rule and budget of the earlier protocol, in new containers.
Require the same execution block counts (3 and 222), a zero idle read
delta, exact byte agreement and the original plans for a clean match.
Record smaller coverage as a loss of comparability. Keep original
failures. Even exact counts cannot identify pages or verify completions.
