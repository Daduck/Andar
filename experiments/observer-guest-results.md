# 7b.2 · Independent guest stock control

**Diagnostic only.** All 1,536 measured scans matched the guest's own
reference. Four of 24 pairs exceeded the registered 5% limit. The start
of timing also has an unresolved overlap with another host job. Do not
qualify a cost study or forward reads. Keep [7c on hold](../docs/decisions/0016-range-observer.md).

## What ran

Revision 0eb33b0 registered the [guest protocol](observer-widths.md#independent-guest-control)
before capture. The dedicated x86-64 guest ran Ubuntu with kernel
6.8.0-155-generic, four virtual CPUs, 8 GiB and Docker Engine 29.10.2.
Each disposable container had two CPUs, 512 MiB, no swap, no network
and no host mounts. Both stages ran in a single boot. The VM shut down
automatically. No other host contributed execution times.

The guest repeated the one-million-row width check with 16 MiB of
shared buffers. All 256 untimed scans met the requirements. An
independent recount found 710,294 operations covering 1,065,216 pages.
The stock run used the same pinned PostgreSQL 19.0 build throughout.
Both offline stock reports matched the initial report byte for byte.
An independent ARM64 host reproduced both the width and stock reports
byte for byte. Its separate decoder checked every recorded time sum
against the raw SQL output using decimal arithmetic. Every stream scan
read 3,401–4,393 shared blocks. Cold scans read all 4,425.

## All stock pairs

Each entry is the absolute change from the first run. Each run sums
32 execution times in microseconds after one warmup. Classification
uses the full values. All pairs matched work. No pair was repeated,
removed or substituted.

| Method | Limit KiB | Profile | Pair 1 | Pair 2 | Pair 3 | Within 5% |
|---|---:|---|---:|---:|---:|---:|
| sync | 8 | stream | 3.50% | 4.42% | 1.72% | 3/3 |
| sync | 8 | cold | 1.31% | 0.48% | 15.35% | 2/3 |
| sync | 128 | stream | 0.29% | 1.50% | 0.26% | 3/3 |
| sync | 128 | cold | 0.77% | 14.74% | 1.03% | 2/3 |
| worker | 8 | stream | 16.70% | 1.24% | 2.19% | 2/3 |
| worker | 8 | cold | 0.97% | 1.04% | 0.71% | 3/3 |
| worker | 128 | stream | 1.46% | 3.49% | 2.89% | 3/3 |
| worker | 128 | cold | 0.66% | 1.51% | 9.14% | 2/3 |

## Where timing changed

The median absolute difference was 1.48%. The largest was 16.70%.
As a diagnostic after the run, compare the first eight scans of each
member, then the next eight, and so on. Positive means the second run
took longer. The last column counts individual scans whose change had
the same sign as the full pair.

| Pair outside 5% | 1–8 | 9–16 | 17–24 | 25–32 | Same direction |
|---|---:|---:|---:|---:|---:|
| sync 8 cold 3 | +15.65% | +15.57% | +14.69% | +15.49% | 32/32 |
| sync 128 cold 2 | −10.91% | −16.12% | −15.15% | −16.78% | 31/32 |
| worker 8 stream 1 | +1.05% | −29.96% | −31.28% | −7.15% | 22/32 |
| worker 128 cold 3 | −37.75% | +1.32% | +0.86% | −0.47% | 21/32 |

Both sync deviations persisted across all four groups. In the last
worker pair the largest difference was concentrated at the start.
The groups describe the original sums. They do not change the warmup,
the measured work or the decision.

## Limits

The supervisor paused before timing when another job appeared during
untimed replay. After a fresh idle and capacity check, the stock command
replayed its reference before starting PostgreSQL. A second host job
appeared during that replay. The last busy sample was at 15:38:08 UTC.
The first clear sample was at 15:38:16. The first member's settings and
SQL files were timestamped 15:38:14 and 15:38:15 in the guest. Host and
guest clock agreement was not verified for attribution. The eight-second
polls cannot bound all overlap. Brief status queries also ran during
the study. These observations cannot establish the cause of the noise.

## Reproduce the analysis

Use the [registered procedure](observer-widths.md#reproduce) for the
guest's own width and stock journals. Keep the original binary reference.
With the guest's output under `runs/guest`, run the following offline.

```sh
python -m lab.exposure million runs/guest/million runs/guest/capture > runs/guest-width.json
python -m lab.exposure million-stock runs/guest/stock runs/guest/capture --width-journal runs/guest/million > runs/guest-stock.json
python bench/observer/check_widths.py runs/guest/million runs/guest-width.json
python bench/observer/check_stock.py runs/guest/stock runs/guest-stock.json runs/guest-width.json --details
```

For the next diagnostic, test whether the gap persists across two
blocks in the same backend compared with separate server starts. First
verify that both schedules reproduce the same per-scan work. Sample host
activity at the boundary of each member and record any uncertainty.
Register the order and budget before collecting times. Keep all existing
thresholds and retain this result.

## Untimed sequence protocol

Hypothesis before capture: retaining the backend may change the stream
read profile. Eviction should keep cold reads identical. Reuse the
registered guest, native packet, fixture, four cells, fixed order,
per-cell limits and isolation. Use only stock PostgreSQL. Disable
execution summaries and scan timing. For stream then cold, run two
blocks in one connection, restart the server, then run one fresh block.
Each block prepares the query, checks the plan, warms up once, executes
32 scans and checks the sum. Deallocate between blocks. Preserve the
original eviction schedule and verify settings and backend continuity.

Compare all 32 read and hit counts with the first block. Require the
restarted control to agree and every block to meet the existing exposure
floor. Report any mismatch in the retained connection. A single
mismatch rejects that schedule for the current workload. This test
does not identify the source of any timing variation.

## Untimed sequence result

The protocol at 42490b5 preceded capture at 9ae4113. All four cells
gave the same result. Each row below summarizes 128 scans across
the four cells. Counts are PostgreSQL shared blocks per scan.

| Profile | First block | Same connection | After restart | Changes in same connection |
|---|---:|---:|---:|---:|
| Stream | 3,401–4,393 | 2,409–3,305 | 3,401–4,393 | 128/128 |
| Cold | 4,425 | 4,425 | 4,425 | 0/128 |

All 256 restarted scans matched their first block and the previous
guest reference in order. All 128 retained stream scans fell below
3,319 shared reads. The result rejects reusing one connection across
both blocks for this workload. It does not isolate the effect of the
backend from the shared state retained by a running server. Cold
alone cannot qualify both profiles. Keep separate starts.

The guest replayed the reports twice and powered off. An ARM64 host
reproduced the exact report and independently checked 768 scans from
the raw plans. The procedure below uses the same packet and binary
reference as the stock control. Only the first command launches
containers. Use a fresh directory, retain the first report and compare
the complete reports after two offline runs.

```sh
python -m lab.exposure sequence runs/sequence runs/capture --run runs/binary-build/binary.tar
python -m lab.exposure sequence runs/sequence runs/capture
```

Before any further timing, design a host-side check at the start and
end of each member. Record scheduling and competing activity outside
the SQL session. Test its handling of a busy or unavailable host using
synthetic events. Preserve the restart schedule and 5% threshold.
