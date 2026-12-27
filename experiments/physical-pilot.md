# E3 | acceptance on two physical computers

The private pilot passed on a Windows x86-64 desktop and a separate
native ARM64 MacBook Pro using Rust 1.101.0, locked release builds of
`af3bdf3cb14d22ab48ebd90b0a0201762911443e` and distinct resource
groups. The operator confirmed two computers. Journal labels alone
would be insufficient. See [the procedure](../docs/private-pool.md)
and [the subsequent replication protocol](physical-study.md).

## Delivery evidence

Both clients pulled approved jobs from a private HTTPS coordinator
on the desktop. The read-only website stayed on loopback. The first
worker ran repeat and the second ran shuffle. Their mixed campaigns
overlapped for the entire second mixed lease. Each cohort had its own
release binary, calibration, A/A, paired comparisons and observer costs.
Five accepted campaigns contained **576 verified pairs**. No score was
imported from the expired attempt.

| Campaign | Host | Pairs accepted | Grant UTC | Acceptance UTC |
|---|---|---:|---|---|
| Repeat | Windows | 66 | 23:40:45 | 23:43:18 |
| Mixed | Windows | 189 | 23:43:19 | 23:52:00 |
| Shuffle | macOS | 66 | 23:45:45 | 23:47:12 |
| Mixed | macOS | 189 | 23:47:15 | 23:51:08 |
| Shift after, generation 1 | Windows | 0 | 23:52:06 | Expired |
| Shift after, generation 2 | macOS | 66 | 23:56:01 | 23:57:35 |

Coordinator times are from 2026-12-26 UTC. The operator stopped the
service only after the first shift lease was durable. Its 30-second
lease expired during the outage. The desktop completed all 66 pairs
offline. The operator observed heavy background load during this
attempt. Its results are excluded. The same service restarted on the
original address, credentials and database. It recorded expiry and
granted generation two on the other group. At 23:57:38 the desktop
returned the complete original. The ledger recorded it as late. The
group remained fenced to its original cutoff.

The original outbox digest matched the late ledger entry. A separate
isolated import reconstructed all 66 original pairs without writing
to the accepted series. Redelivery of an identical repeat receipt
returned duplicate. A modified size returned conflict. The journal
retained one accepted generation per campaign and 576 accepted jobs.
Two offline rebuilds of the pilot export with the original evaluator
were byte-identical (3,273,109 bytes). The independent local coordinator
check also passed with the private service stopped.

Including the full lost reservation the pool charged 1,659.06 seconds,
18,892.96 lane seconds, 643 attempts and 7,680 MiB of reservations.
The 67 charged attempts on the lost lease include one unused retry.
This workload mix and intentional outage do not estimate scale-out.

## Local controls

These are historical pilot inputs using seed 42. Each row gives the
median of five signed pairs against locally selected LRU. Percentages
above zero are improvements. All listed file-byte effects cleared the
local band. Rate and p99 were both resolved on macOS at depth 1 only
among the primary comparisons. Depth 4 remained diagnostic.

| Host | Depth | Policy | File bytes | A rate | A p99 |
|---|---:|---|---:|---:|---:|
| Windows | 1 | Window 32 | +20.40% | +27.12% | +13.13% |
| Windows | 16 | Window 32 | +20.37% | +30.84% | +30.66% |
| Windows | 1 | Resident 2Q | +19.82% | +44.43% | +21.73% |
| Windows | 16 | Resident 2Q | +19.79% | +16.44% | +18.83% |
| macOS | 1 | Window 32 | +20.40% | +25.28% | +12.29% |
| macOS | 16 | Window 32 | +20.15% | +22.11% | +9.33% |
| macOS | 1 | Resident 2Q | +19.82% | +21.41% | +10.80% |
| macOS | 16 | Resident 2Q | +19.80% | +4.27% | +1.09% |

Window 32 passed the complete mixed rule only at depth 1 on macOS.
Resident 2Q saved bytes on both computers and missed 20% on both.
LRU retained 4,055 slots with 33,549,303 bytes on Windows and
33,549,319 on macOS. No transfer of timing levels, physical device
savings, policy change or general performance claim follows.
