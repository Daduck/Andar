# E7 | Physical recovery before scaling

**Recovery verified. Scaling pending.** Two physical Windows x86-64
workers used native locked Rust 1.101.0 builds of
`20dd1117f0ca44d82e6306ee809f4a05683734b7`.
Each used one physical group. Both have 16 logical processors.
The coordinator host has about 62 GiB usable RAM and the second host
about 32 GiB. Keep identities, build digests and addresses private.

The [operator procedure](scale-run.md) prepared 589 definitions.
The first worker completed a tiny seed-910001 simulation and retained
its outbox. The coordinator restarted with the same journal before the
replacement grant. Elapsed times below are coordinator seconds from
the first grant rounded to the nearest second.

| Seconds | Generation | Event |
|---:|---:|---|
| 0 | 1 | Original grant |
| 45 | 1 | Expired at the end of the reservation plus grace |
| 56 | 2 | Granted to the other physical group |
| 57 | 2 | Accepted once |
| 63 | 1 | Completed original receipt classified late |

Both full proofs passed isolated evaluation. The original matched the
late ledger entry. The replacement alone populated accepted history.
The lost reservation consumed 30 wall seconds, 60 CPU seconds, one
trial and 128 MiB of the budget. The diagnostic adds no research
coverage. It demonstrates restart, expiration, reassignment and late
delivery across two machines.

The private monitor displayed the real recovery and [native reader
results](blood/results.md). Desktop and mobile checks covered 1366
and 375 CSS pixels, signed changes, stale data and recovery. The third
physical group still requires enrollment at the pinned revision.
At this checkpoint all 108 matched jobs and 480 possible long-window
jobs remained held. No marginal throughput, load balance or sustained
three-machine reliability can be inferred until the [registered
windows](scale-language.md#e7) run and the offline audit passes.
