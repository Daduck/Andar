# 6a · Immutable segment experiment

## Registration

Hypothesis: a raw 8 KiB payload aligned within its file and an external
index can reduce requested bytes and calls for contiguous reads, at a
cost in index space. Compare with the existing buffered ANDARP01 point
reader. No compression, OS cache reset, direct I/O, ranking or migration.
Use the same 8,224 deterministic pages in two relations, generation 42.
Build once in a new private directory. Use 32, 128, 512, 2,048 and
8,192 pages per segment (256 KiB through 64 MiB). Require the tails as
well as full segments. Keep all source files intact.

At depth one on the controller, replay 512 fixed points and 256
sixteen-page ranges, including segment and relation edges. No range
may cross a relation. Check every byte independently. Count page-data
read requests and bytes at the reader boundary, excluding metadata,
and report retained metadata separately. Primary outcome is exact
request and byte accounting, with fewer calls preferred for equal
work. Larger segments may cost much more on a whole-object miss.
Also model fetching a whole segment on every miss with no retained
cache. Keep modeled and buffered bytes separate. Record point latency
and process CPU as diagnostic observations only. The controller is
in use. No timing threshold, timing winner or comparison across hosts.
One serial pass, at most 1 GiB retained and five minutes per command.

Require generation, cluster, fork and relation isolation, checked
bounds, torn and missing files, stale metadata, mixed generations,
payload corruption and interrupted publication. A reader must keep
its publication even across rollback. A new publication of identical
bytes gets a new epoch. Test failure before each visible transition
and re-open after a successful switch. Simulate process interruption
on a local filesystem. No power-loss durability claim.

## Related checks

Prepare 7d offline against closed synthetic exports. Match full page
identities and complete bytes, account for advice, failed and partial
I/O, retries and stale or damaged replies. No live adapter until the
[forwarding decision](../docs/decisions/0016-range-observer.md).
Run a separate [7c.1](forward-units.md) rehearsal on local synthetic
journals through capture validation and combined replay, including
an interruption. Reject rehearsal data in the official evaluator.
Never include the rehearsal in measured progress.

## Reproduction

Use an idle lab slot, a locked local release and a fresh root. Keep
the original fixtures. See the [format contract](../docs/decisions/0018-immutable-segments.md).

```sh
cargo test --locked -p andar-core segments::tests
cargo build --locked --release --example segments
python -m lab.segment_study runs/segment-sweep
```

The example checks every page against the generator. Python independently
recounts calls, bytes, whole-segment traffic and file lengths. Latency
uses sorted samples at indices floor(n/2) and floor(99n/100), starting
at zero. CPU covers setup, verification, publication and both read streams
in the child. Metadata counts file bytes, excluding filesystem allocation
and in-memory structures.

## Result

At `989fbc2` one buffered Windows pass matched every byte in all six
layouts. The 512 point reads requested 4,198,400 bytes in v1 and
4,194,304 in each segment layout. Each made 512 calls. The 256 ranges
returned 33,554,432 useful bytes. The table counts requests at the
reader boundary. The last column models an entire object per touched
segment per range with no cache. No cloud requests were made.

| Layout | Metadata B | Range calls | Requested B | Modeled whole B |
|---|---:|---:|---:|---:|
| v1 | 65,824 | 4,096 | 33,587,200 | n/a |
| 256 KiB | 230,360 | 374 | 33,554,432 | 98,041,856 |
| 1 MiB | 230,360 | 287 | 33,554,432 | 298,582,016 |
| 4 MiB | 230,360 | 267 | 33,554,432 | 1,108,082,688 |
| 16 MiB | 230,360 | 261 | 33,554,432 | 4,329,308,160 |
| 64 MiB | 230,360 | 257 | 33,554,432 | 17,046,437,888 |

Diagnostic timing on a controller in use, one pass in table order.

| Layout | Point median / p99 µs | Range median / p99 µs | Process CPU s |
|---|---:|---:|---:|
| v1 | 12.2 / 60.1 | 163.3 / 1,110.5 | 0.188 |
| 256 KiB | 41.3 / 471.5 | 213.9 / 995.8 | 0.422 |
| 1 MiB | 39.0 / 222.0 | 182.4 / 1,866.8 | 0.313 |
| 4 MiB | 41.1 / 413.9 | 194.9 / 793.0 | 0.328 |
| 16 MiB | 58.8 / 946.8 | 274.8 / 5,552.5 | 0.422 |
| 64 MiB | 46.4 / 953.5 | 222.3 / 2,367.4 | 0.266 |

The hypothesis held for calls and requested bytes, but moving checksums
out of the payload saved only 32 KiB across all ranges. Metadata grew
by 164,536 bytes. Both medians increased at every size. The prototype
opens each touched segment on demand while v1 retains its file. Opening
files, checksum work, caching, run order and concurrent activity could
all matter. A future study could isolate handle reuse with a fixed
descriptor budget. There is no basis here for migration, a timing
winner or a device-level claim.
