# 5a | Pressure was real. Lookup damage did not replicate.

**Decision A. Model competing databases and remote storage in 5b.**
Under the fixed workload, both machines showed substantial file refaults
and Linux block reads while the active heap and index stayed hot. Neither
established a material loss of lookup p99 or completion rate under pressure.
The uncertainty on x86 leaves room for harm. This study cannot establish
a general latency guarantee, a need for a new cache or an adapter.

Read the [frozen protocol](pressure-study.md), [operator guide](pressure-run.md),
[full paired results](pressure-matrix.md) and [supplement](pressure-supplement.md).
All percentages below compare paired changes **within** one machine.
Positive means improvement. Separate absolute medians can give a different
ratio from the median paired change.

## What ran

Two separate computers completed 205 accepted members each at
`27b01afd8619460603b075ed5f3d8e93515602fa`. One had an existing WSL2
engine with other background containers. One ran a disposable native
Apple virtualization guest. A third Windows host had a matching checkout
but no reachable local Linux Docker daemon or verified idle signal.
It contributed no measurements. No waiting barrier, shared calibration
or CPU emulation was used.

| Environment | Windows x86-64 | macOS ARM64 |
|---|---|---|
| Host | Windows 11 build 26300, Ryzen 7 9800X3D, 16 logical CPUs, 63,091 MiB visible | macOS 27.3.1, M5 Pro, 15 CPUs, 24 GiB |
| Guest | WSL2 6.6.87.2, 16 CPUs, 32,390,696,960 bytes visible | Lima 2.3.2, Ubuntu 26.04, 7.0.0-48-generic, 4 CPUs, 7,244,054,528 bytes visible |
| Docker engine / host Python | 29.10.2 / 3.12.10 | 29.1.3 / 3.15.3 |
| Scheduled accounting | 7,198.34 s, 112.9 MiB retained | 6,763.99 s including 180 s lost, 119.2 MiB mirrored |
| Accepted readiness and A/A | 2,843.25 s | 2,593.90 s |
| Logged lookups / timed reports | 10,903,786 / 456 | 10,903,903 / 689 |

The [two native image children](pressure-run.md#environment) both reported
Debian PostgreSQL 19.0-2.pgdg13+1, GCC 14.2.0-19 and 8 KiB blocks.
Each container had four CPU equivalents. The primary server used worker
I/O, a 16-block combine limit, effective I/O concurrency 16, 128 MiB
shared buffers, 4 MiB work memory, zero workers per gather, timing on,
autovacuum and JIT off, fsync on. The 1 GiB limit included the server,
clients and file cache. Each report used an unlogged heap. The hot
relation with its index occupied 5,922,816 bytes. Lookup plans used
the primary key. Report plans used a sequential scan. All accepted lookup
logs reconciled without transaction failures. No temp files,
CPU throttling events, container swap or OOM were observed in the two
primary series. These controls describe a read-only synthetic workload.

## Evidence for three states

Medians from 20 independent second probes per state on **each** host.
Each host classified 45 resident, 50 cached (including five larger-cap
members) and 110 pressure observations across the full schedule.
The probe precedes the timed workload. PostgreSQL blocks and Linux
traffic measure different layers.

| State | Heap MiB / rows | History hits / reads on each host | x86 Linux MiB / refaults / stall ms | ARM Linux MiB / refaults / stall ms |
|---|---|---|---|---|
| Resident | 8 / 7,168 | 1,024 / 0 | 0 / 0 / 0 | 0 / 0 / 0 |
| Cached | 192 / 172,032 | 15,770 / 8,806 | 0 / 0 / 0 | 0 / 0 / 0 |
| Pressure | 1,280 / 1,146,880 | 15,726 / 148,114 | 947.32 / 242,528.5 / 15.07 | 426.52 / 109,189 / 2.05 |

H2 is supported at the guest boundary. The middle case generated
PostgreSQL reads with no median charged block traffic. In the pressure
case file refaults and PSI stalls accompanied reads. Nothing in these
counters identifies host SSD requests. Full RAM or PostgreSQL buffer
misses alone would have misclassified the cached case.

## Lookup interference and recovery

Five pairs per row per host. Values are lookup-only and fixed-scan p99
in microseconds, followed by median paired improvement. The
[matrix](pressure-matrix.md) includes all five changes, rate and
recovery observations, inclusive quartiles, scan costs and noise bands.

| Condition | Clients | Windows x86-64 | macOS ARM64 |
|---|---:|---|---|
| Resident | 1 | 584 → 545, +6.68%, unclear | 1,075 → 1,069, −0.66%, within noise |
| Resident | 8 | 414 → 427, −3.14%, unclear | 1,036 → 1,045, −1.54%, within noise |
| Cached | 1 | 527 → 540, +3.91%, unclear | 1,064 → 1,070, −3.35%, within noise |
| Cached | 8 | 421 → 406, +3.56%, unclear | 1,047 → 1,033, −0.39%, within noise |
| Pressure | 1 | 490 → 635, −29.59%, unclear | 1,086 → 1,036, +0.38%, within noise |
| Pressure | 8 | 415 → 418, 0.00%, unclear | 1,081 → 1,017, +4.62%, unclear |
| Reserved pressure | 8 | 395 → 420, −7.09%, unclear | 1,051 → 1,031, +1.87%, within noise |

H1 and H3 lack replicated support. On Windows the six lookup A/A p99
bands spanned 15.30% to 785.28%. In the one-client pressure cell
the 340.17% band prevents interpreting even the 29.59% observed loss.
Keep the slow controls. The eight-client pressure cell on ARM straddled
its noise boundary in the favorable direction. A fixed scheduled rate
tests service at that demand. Maximum throughput remains unknown. At eight clients
under pressure, completions/s moved from 1,993.67 to 1,993.42 on Windows
and from 1,993.75 to 1,993.67 on ARM, both within noise. No primary
median throughput effect reached 0.02% in magnitude.

H4 has direct support for page retention. **Zero active heap or index
reads** occurred in all fixed primary pressure trials on both machines
at both client counts. With eight clients, four scans generated median
593,970 history reads and 593,594 bulk reuses on each host. Typical
container CPU rose from 7.35 to 13.70 CPU-seconds on Windows and from
6.01 to 7.18 on ARM. Median schedule lag p99 moved from 192 to 207 µs
and from 937 to 890 µs respectively. This is compatible with limited
buffer recycling. The median report overlap within the 12-second window was 3.686 s on
Windows and 0.809 s on ARM. The scan-only pressure controls measured
792 and 205 ms per scan respectively in one diagnostic member each.
No experiment disabled the ring, isolated scheduling
from CPU or proved a specific cause of latency.

H5 remains unresolved. At eight clients under pressure the median
before / during / after p99 was 426 / 418 / 410 µs on Windows and
1,032 / 1,017 / 1,024 µs on ARM. The first qualifying recovery bins
began at 0, 0, 0, 1, 0 seconds after the last report on Windows and
0, censored, 4, 0, censored on ARM. Zero means the first three seconds
qualified. Windows used a wide 62.49% latency margin. Even lookup-only
controls could fail to recover within the window. Median extra exposure
latency was +0.115 and −0.303 request-seconds respectively. A bounded
after window cannot rule out longer effects.

Continuous scans changed the workload. On Windows, 16 reports per
member accompanied −6.31% p99 improvement, unresolved. ARM completed
59–65 reports per member and recorded 11,513 active reads across five
mixed runs, yet p99 improved 26.80% locally. Its median schedule lag
p99 fell from 897 to 465 µs. More active reads need not imply worse
scheduled latency. CPU wakeups and client scheduling remain possible
explanations. This diagnostic confounds speed and work count.

## Extra RAM and ordinary settings

Each change used its own five stock pairs under pressure at eight clients
and four completed reports per member. All lookup p99 and rate outcomes
in this panel were within local mixed A/A noise.

| Change | Windows p99 / scan improvement | ARM p99 / scan improvement |
|---|---|---|
| Cap 1 → 2 GiB | +1.69% / +60.66% unclear | −4.03% / +21.76% resolved |
| Shared buffers 128 → 256 MiB | 0.00% / +45.68% unclear | −0.40% / −0.29% within noise |
| I/O concurrency 16 → 1 | −2.28% / −156.31% unclear | +4.48% / −117.81% resolved loss |
| Disable periodic samples | −1.36% / −0.51% unclear | −0.59% / −3.68% within noise |

H6 is supported for changing residency. One extra GiB sufficed to make
the large scan cache-served on both machines, with zero median timed
block reads and refaults. The minimum increment is unknown. The ARM
scan median fell from 203 to 160 ms. Reducing I/O concurrency instead
raised it from 205 to 447 ms. Windows mixed scan noise was 13.69%,
above the 10% decision ceiling even for large observed changes. No
setting established a material lookup benefit. The sampling control
retained transaction logging, boundary counters and timed report clients.

## Supplement and limits

A [separately frozen Windows schedule](pressure-supplement.md) at
`41de3fdd1cac5eb81fc81b78ec2be8606b451df1` used 807.73 seconds and 15.7 MiB.
The probe launched two workers and periodic samples observed two in
all five parallel members. The 15.50% scan A/A band and p99 IQR
overlap left both apparent changes unresolved.

| Metric | A → B | Five paired improvements (%) | Q1 / median / Q3 (%) | A/A (%) |
|---|---|---|---|---|
| p99 µs | 417 → 433 | −14.85, −2.93, +1.39, −62.83, −54.52 | −54.52 / −14.85 / −2.93 | 5.24 |
| Done/s | 1994.42 → 1994.58 | +0.004, +0.017, −0.004, +0.008, 0 | 0 / +0.004 / +0.008 | 0.017 |
| Scan ms | 786.53 → 446.80 | +37.88, +40.92, +43.71, +45.22, +41.44 | +40.92 / +41.44 / +43.71 | 15.50 |

The subsequent 8,000/s single-client preflight stopped admission.
Lookup-only p99 was 3.950 ms with 3.834 ms schedule lag p99. During four
reports p99 reached 64.973 ms with 64.859 ms schedule lag p99, exceeding
the 10 ms lag ceiling. Rates were 7,996.25 and 7,995.67/s. This single
**excluded** comparison suggests a queueing question, without qualifying
a performance effect. The supplement ended at 21 accepted, one rejected
and 20 unrun. Do not retry at a more favorable rate.

## Audit and next decision

The ARM supervisor stopped one A/A member for host memory. Its start
record remains charged in full. A restart with 4 KiB less visible VM
memory failed identity checking before admission. The next boot matched
and resumed the same slot. A separate preparation job stopped on user
activity before measurements. The guest stopped after the last job.
Windows ran unrelated background containers, including a restarting
service. These conditions and independent VM storage paths limit generalization.

Use the [replay commands](pressure-run.md#review-and-monitor) with both
completed roots in order and the optional supplement. Both primary
journals and all accepted supplemental receipts replayed twice from
compressed logs. The archived high-load rejection also reproduced its
failed gate separately. Preserve the interrupted start without inventing
an end. The two restricted exports matched byte for byte. The live view
matched both apart from the unavailable slot and positional labels.
The receipt chain checks consistency and requires a separately trusted
terminal digest. Host separation was verified operationally.

Keep the [stock control decision](../docs/decisions/0013-sql-control.md).
Reject the assumptions that a buffer read proves disk work, that a large
scan necessarily evicts hot keys and that reducing reads guarantees a
lower p99. The remaining opportunity is **cost per database at a fixed
service level**. In 5b test equal aggregate memory and offered work,
range-request cost, bandwidth, failures and fairness to the worst
database. Keep a separate future queueing check conditional on needing
a high-load latency claim. No new policy, language or adapter is justified.
