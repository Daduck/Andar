# 4g | Keep the Rust engine

**Decision A.** The experimental Blood implementation reproduced the
tested decisions and file answers. It missed the replacement criteria
on two independent Windows x86-64 machines. Keep the Rust reference.
Preserve the [full paired estimates](matrix.md), particularly the benefit
of separate Windows file handles and the cost in CPU. Keep the reserved
confirmation input unused. No ARM64 result is implied.

## What was held constant

Follow the [registered protocol](../scale-language.md#4g) and
[file procedure](file-protocol.md). The reference uses Rust 1.101.0,
locked Cargo release settings and the unmodified reader. The candidate
uses [Blood 0.0.25](README.md#toolchain), local Clang 20.1.8, release
optimization level 3 and LTO off. The primary Windows machine used the
20dd111 benchmark with the separate decisions example. The second built
76f43f0 independently. The only Rust addition between these revisions
was the example. Both checked out the same Blood source tree, with LF
and CRLF respectively. Checking both encodings reproduced both recorded
digests. Future checkouts pin LF. No agent participated in scoring.

Nine hand cases include eight boundary examples proposed by Gemini
and reviewed against policy semantics. Thirty collision traces and
nine invalid-input checks complement them. The 16-byte slot revision
reproduced 360 simulator rows on each host. Each implementation replayed
53,030,400 requests including warmup twice per host, testing both
capacities at each budget. Equal capacity gave equal decisions.
The LF JSONL digest was
`fc0cbf15ddbeb91479bd570901b44957a0431369adeb0a0986253f31e7656270`.

| Policy family | Rust slots at 16 / 24 / 32 MiB | Blood simulator slots |
|---|---|---|
| LRU, CLOCK, Q2 | 2019 / 3037 / 4055 | 2028 / 3050 / 4072 |
| Second, weigh-3 | 2011 / 3029 / 4047 | 2026 / 3048 / 4070 |

The Blood simulator has no flight pool. The paired file tests charged
that pool and used **4047 slots in both engines**. Serial checks covered
72 policy/workload combinations per host and rejected 11 snapshot faults.
The [serial digest](README.md#serial-files) remained identical. Concurrent
validation covered weigh-3 at D1 and D16 on all twelve workloads plus
mixed D4. Every successful preflight validated complete synthetic pages
and Rust replayed the Blood order. Fault tests rejected a damaged order
and a damaged page. The candidate aborts a failed batch. Continued use
after errors, writes, crash durability and arbitrary key spaces remain
outside the experiment.

## Performance

Each of 48 development cells used 30 fresh processes. A separate D4
diagnostic added 30 on the first machine. The two development studies
charged about 394 and 473 wall seconds locally. All 49 order proofs
and all verdicts were checked offline. Every scan met its ten-second
limit. The [tables](matrix.md) give the signed median, inclusive quartiles
and local noise bound per metric, including negative results. Positive
means better for Blood. Parentheses here indicate inconclusive results.

| Host | Workload | Depth | Throughput | A p99 |
|---|---|---:|---:|---:|
| 1 | Mixed | 1 | (−5.84%) | (−9.68%) |
| 1 | Mixed | 16 | (+292.71%) | (+81.08%) |
| 1 | Repeat | 1 | (+5.30%) | (+1.20%) |
| 1 | Repeat | 16 | (+149.17%) | (+78.43%) |
| 2 | Mixed | 1 | +5.93% | (+1.12%) |
| 2 | Mixed | 16 | +199.76% | (+77.21%) |
| 2 | Repeat | 1 | +14.64% | (+2.72%) |
| 2 | Repeat | 16 | +62.88% | +71.05% |

Only one of these eight rows cleared both 10% thresholds. Independent
A/A noise exceeded 5% on several large effects. Host 1 had three
resolved throughput gains, one flat and twenty inconclusive outcomes.
Host 2 had seventeen gains and seven inconclusive outcomes. Both showed
a resolved throughput gain for the 2176-page transition at D16 and a
resolved A p99 gain for shift-during at D16. Neither repeated both
benefits together on the required cells. On host 1, D16 uniform process
CPU worsened by 46.21%. D1 overlap A p95 and scan duration worsened by
5.22% and 4.48%. On host 2, D1 range-2176 A p95 worsened by 0.80%.
Do not pool measurements or select another policy from these outcomes.

At D1 each engine served 132,768 measured mixed requests with 90,203
cache hits and 42,565 source reads. Repeat had 116,337 hits and 16,431
reads. Shared completions can separate misses from source reads at D16.
Host 2 mixed D16 used median process CPU of about 8.71 and 13.89 µs
per measured request for Rust and Blood respectively, including warmup
and reporting. The paired CPU comparison there was inconclusive.

## Which differences transferred?

**File access.** Rust uses seek_read on a shared synchronous file.
Blood's [Windows runtime](https://github.com/anomalyco/blood/blob/v0.0.25/std/sys/pal/win/fs/io.blood)
can use an auxiliary overlapped handle and per-thread event, with a
fallback path. The path taken was not traced. In an independent seed-42
Rust diagnostic we changed only handle assignment, opening one checked
handle per lane while keeping the reader, policy, capacities, file and
checksums. Host 2 D16 mixed throughput improved 118.50% and A p99
improved 71.24%. Repeat improved 27.53% and 63.93%. D1 showed no
resolved improvement. Host 1 D16 medians pointed the same way, but
noise precluded a verdict. The change costs 120 more inline bytes plus
kernel objects. CPU medians worsened at D16 on both hosts with wide
control bands. This supports testing Windows handle contention before
changing cache policy or language. It does not isolate a language effect.

**Coordination.** Both readers choose admission under a mutex, load
outside it and publish under the mutex. Rust notifies a common condition
variable. Blood signals registered followers per flight. One instrumented
host 1 mixed D16 Rust run saw 3 followers and 22 wakes. Repeat saw
52 followers and 470 wakes. Across 132,768 requests the respective
mean observed lock waits were 0.63 and 6.06 µs, versus 0.42 and
0.52 µs held. With separate handles, mean wait rose to 7.26 and
12.00 µs while wakes fell to 0 and 26. More simultaneous completions
can move the bottleneck to publication. These single observations include
instrumentation overhead. They cannot establish a change in tail latency.

**Storage and copies.** Both implementations deliver full pages. Rust
returns an inline page, reserves a result per flight and may materialize
temporaries. Blood reuses one 8200-byte record and one 8192-byte answer
per lane, copies admitted pages and stores an extra reply only with
waiters. Rust's logical cache copy counter averaged 0.70 and 0.91 per
request in the two original D16 observations. It excludes machine-level
temporaries and source decoding. Exact allocator calls, optimized copy
counts and device reads are unknown. Both reuse preallocated resident
slots. Blood's dense 65,536-entry index assumes a bounded synthetic
address space. Narrowing only the Rust list links saved 32,376 bytes
at 4047 slots and produced no resolved throughput or A p99 gain in
four cells. Avoid imposing a 16-bit slot limit on the general engine.

**Memory.** Resident payload was 33,153,024 bytes in both readers.
Rust charged 33,548,911 bytes and Blood 33,497,528 bytes including
metadata and flights. The difference is 51,383 bytes. Blood's reported
peak RSS improved in all 48 development cells, by 2.54–8.21%.
On host 1 mixed D1 the median peak gap was 3,821,568 bytes, much
larger than the layout difference. Rust merges lane vectors, retains
events and samples, and sorts percentile scratch in the child. Blood
stores packed samples and delegates reduction to Python. It reads peak
RSS before emitting samples. The controller's memory is excluded.
These are different process boundaries. They do not measure pressure,
OS-cache residency, or the saving of a complete replacement.

## Build and maintenance

A single [fresh-output build](README.md#compiler-and-test-checks) on
host 1 recorded 4.83 s wall, 18.45 s CPU and 921 MiB peak job commit
for the whole Rust CLI. The smaller Blood executable took 1.06 s wall,
2.50 s CPU and 310 MiB peak job commit. The largest single process used
234 and 303 MiB committed respectively. Caches and package scope differ.
Three isolated cache tests passed in both native release and VM modes.
Explicit capabilities, typed errors and short mutable borrows were
useful. The [toolchain limitations](README.md#risks-and-useful-features),
separate Windows runtime, incomplete error recovery and additional
verification burden weigh against adoption.

Keep these programs isolated. A follow-up Windows test should compare
one shared handle with independent handles over longer, calibrated
epochs, charging CPU and kernel resources. Preserve the existing
reference. With [E7 complete](../scale-results.md), prioritize the [PostgreSQL
pressure control](../../bench/postgres/README.md#planned-pressure-control).
First establish whether the same workload actually harms SQL lookups.
