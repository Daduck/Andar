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
