# 7b.2 · Read calls, scheduling and CPU

## Counter preflight

The [balanced study](observer-limits.md#result) matched page counts
but measured completions only on a separate instrumented server.
Can per-process counters show whether stock PostgreSQL actually makes
fewer calls and undergoes fewer context switches for the same pages?

In the existing isolated guest, use one disposable stock worker-mode
fixture of 600,000 rows, one warmup, 32 untimed sums, five fenced
snapshots, two CPUs, 512 MiB and 90 seconds. Require the exact answer
and advancing read-call, returned-byte and context-switch counts
across the tracked processes. Keep the existing identity, lifetime
and CPU checks. Do not change privileges or kernel settings.

Record [Linux process I/O](https://man7.org/linux/man-pages/man5/proc_pid_io.5.html)
fields `syscr` and `rchar`, and the two context switch counts from
[process status](https://man7.org/linux/man-pages/man5/proc_pid_status.5.html).
Read-like calls can include unrelated work and waited-for children.
Returned bytes do not measure storage-device traffic. The counters
are sampled in sequence and may include client pauses or evictions.
Never assign a system call or context switch to an individual query
from these snapshots.
