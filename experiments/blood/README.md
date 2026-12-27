# Blood feasibility study

This directory contains a local implementation experiment under the
[4g protocol](../scale-language.md#4g). It has no role in worker
authentication, scheduling, scoring or deployment. Use only locally
generated inputs in a disposable directory. Review before running.

See the [decision and limits](results.md) and [all paired estimates](matrix.md).
The original 32-byte slot results below predate the final layout.

## Toolchain

Use the [publisher's release](https://github.com/anomalyco/blood/releases/tag/v0.0.25)
built from `427981f4d5a53da52eaa1f70b75170bd23c2de46`.
Check the downloaded archive before extracting to an isolated directory
under runs. Put its bin directory on the session path. Preserve the
bundled share directory and notices. Set BLOOD_TOOLCHAIN to local.
Never install an unreviewed newer compiler automatically.

| Native target | Archive SHA-256 |
| --- | --- |
| Windows x86-64 | `5a1b0c39c73243f5371d05e60f9f9880255f1d8e3b5069a86c4c77f4bf81b914` |
| macOS ARM64 | `d480f13c805a11a829297fd5dcc9cb0cef71fbcbbacae87725dd3edaabdbe566` |
| Linux x86-64 | `0c5e90877eda2a174500dbe02f37b35b0c5e771a7e60919b3eb42cb517fd7e84` |
| Linux ARM64 | `68a0dd09f4386ee8a39c4120857e015fc94afa1830ca98341bb7a0fb294b2249` |

The [Windows port](https://github.com/anomalyco/blood/blob/v0.0.25/docs/windows-bootstrap.md)
is experimental. Our Windows toolchain reports Blood 0.0.25 (#02fef4fd,
store vintage #e480e909), Clang and LLD 20.1.8 with the MSVC C++ tools
and Windows SDK. Other targets require their native tools as described
in the [platform table](https://github.com/anomalyco/blood/tree/v0.0.25).
Archive availability is distinct from a successful Andar run. See
[licenses](../../THIRD_PARTY.md).

## Risks and useful features

The publisher describes an early pre-alpha with no compatibility
guarantee and acknowledges [gaps in ownership checking](https://github.com/anomalyco/blood/blob/v0.0.25/.github/SECURITY.md).
A successful check cannot prove the absence of lifetime bugs. Prefer
owned vectors, short borrows and explicit mutation. Avoid raw pointers,
foreign shims and network capabilities. Keep file effects at the boundary
and make malformed input a typed failure. Ownership and type checking
are also moving targets. The pinned release addresses a
[rejected loop temporary](https://github.com/anomalyco/blood/issues/8021),
[repeated checking of recursive groups](https://github.com/anomalyco/blood/issues/8326)
and [ThinLTO inlining regression](https://github.com/anomalyco/blood/issues/8301).
Record the exact build flags, version and binary digest for every study.
Rebuild from a separate store before drawing reproducibility conclusions.

The [file service](https://github.com/anomalyco/blood/blob/v0.0.25/std/sys/fs.blood)
appends positional reads into an owned byte buffer. Clear it between
records and verify the exact length and offset. Windows uses a
[separate read loop](https://github.com/anomalyco/blood/blob/v0.0.25/std/bytes.blood).
A complete reader must still reject short reads and damaged pages.
The system service and runtime differ across targets. Scoped tasks,
mutexes, channels and atomics exist. A task count does not establish
simultaneous reads. Native task scheduling and deterministic VM tests
have different semantics. Require overlap, observable order and a
bounded working set before claiming concurrent parity.

The [verify package](https://github.com/anomalyco/blood/tree/v0.0.25/pkg/verify)
supports property generation, shrinking and finite model exploration.
A small bounded model could check uniqueness, capacity and eviction
invariants. It cannot certify the runtime, filesystem or compiler.
Keep the independent cross-language corpus usable without that package.
Use the bundled concurrency, testing and performance guides to distinguish
unit tests, profiler traces and microbenchmarks from qualifying pairs.

## Differential contract

The [Rust example](../../crates/andar-bench/examples/decisions.rs)
exports the existing small ANDTRC02 generator and little-endian identity
oracle. It observes the actual Rust victim through destruction of a
displaced inline value. No reference policy is reimplemented. The small
hand fixtures use short record sequences under the same header. Both
readers check the header shape, record order, key range and oracle.
The harness supplies the canonical seeded workload and validates repeated
outputs. A short fixture is insufficient evidence of generator identity.

One little-endian u32 per request, including warmup, encodes bypass (0),
hit (1), admission without eviction (2) or admission replacing page
ordinal k (3 + k). A uses ordinals 0–32767 and B uses 32768–65535.
The first 20,000 A requests warm the cache. Summaries exclude warmup.
The first eight [hand vectors](vectors.jsonl) came from an independent
Gemini contract review and were checked against the policy definitions.
The ninth distinguishes suppression of sampling from suspension of the
miss counter. Every miss advances that counter.

The Blood simulator uses a dense index over this bounded key space.
Charge its fixed index, vector headers, links, sentinel and optional
4096 packed hints, plus the 8192-byte payload per resident slot.
The simulator models payload capacity without storing pages. Rust charges
the existing reader including its flight buffers. Report both capacities
and replay both at each distinct slot count. Layout differences and a
smaller concurrency reserve can explain different results at equal
budgets. Neither estimate measures RSS.

## Reproduce the simulator

From a clean checkout, build the private Rust reference with
`cargo build --locked --release -p andar-bench --example decisions`.
Copy package.blood and src from this directory into a fresh runs/blood-build
directory, preserving the src subdirectory. With the verified compiler,
standard library and linker on the session path, run these commands there.

```sh
blood --version
blood check --db ./store --all-errors
blood build --db ./store --release --opt 3 --lto off -o ./blood-cache
```

On Windows use blood-cache.exe as the output name. Return to the repository
root. Append .exe to both executable paths on Windows.

```sh
python experiments/blood/check.py target/release/examples/decisions runs/blood-build/blood-cache --out runs/primary.jsonl
```

Omit --out for just the hand, collision and rejection tests. The full
check creates a new file and refuses to overwrite an existing one.
Compare the complete output digest only on platforms with the same
layout accounting. Compare logical decisions by trace, policy and
slot count otherwise.

## Compiler and test checks

Keep the measured source directory unchanged. In a separate disposable
build directory, copy cache_tests.blood into src alongside the other
sources. Test both code generation and VM evaluation.

```sh
blood check --db ./store --all-errors
blood test --db ./store --engine native --release
blood test --db ./store --engine vm
```

On Windows x64, with the compilers on PATH, the local toolchain selected
and locked Cargo dependencies cached, run the following from the root.

```sh
python experiments/blood/build_cost.py runs/build-cost
```

Use a new directory. This builds Rust then Blood once each under the
worker lock. Each Windows job contains a Python launcher, compiler and
descendants. Its peak committed bytes differ from resident memory.
Output and Blood database are fresh. Filesystem caches are uncontrolled.
The Rust CLI includes functionality outside the candidate's remit.
These observations estimate development costs only.

## Serial files

The [native protocol](file-protocol.md) specifies resource accounting and
separates correctness from timing. After simulator verification, build
andar-bench with `python -m lab.slot`. Run the following in a clean
checkout using the same Rust example and Blood executable. Add .exe
on Windows. Keep runs on a local disk.

```sh
python experiments/blood/file_check.py target/release/andar-bench target/release/examples/decisions runs/blood-build/blood-cache runs/serial.jsonl
```

The check creates its own temporary snapshot. The Blood CLI validates the
whole input trace against the supplied oracle, including each request's
identity, and validates every byte of the synthetic result. The driver
copies both inputs directly from Rust preflight. It compares all Blood
admissions and victims with the serial Rust oracle. The reader rejects
the first failure and discards all state. It cannot provide continued
service after a failed fill. This limits the equivalence claim to these
closed runs.

Windows verified 72 combinations including the uncached path and both
engines rejected 11 snapshot faults. The serial JSONL digest was
`ec8eda9dd997294fe85041f2d35ed3be5440bd93a00c774167206889a8662c36`.

## Concurrent validation

The parallel reader bounds outstanding fills at 16 and releases the
pool mutex during positioned file reads. Followers register under that
mutex and wait on the flight's semaphore. A completed page remains
available until the last registered follower copies it. Failure wakes
followers and invalidates the batch. The fixed pool includes 16 page
buffers, the index, flight descriptors and signaling objects. Per-lane
record and answer scratch and the benchmark sample arrays are separate.

Run the order check with the same three executables and a fresh directory.

```sh
python experiments/blood/order.py target/release/andar-bench target/release/examples/decisions runs/blood-build/blood-cache runs/orders
```

Validation checks every answer and records logical ticks at lookup,
publication and follower copy under the same mutex. Rust reconstructs
admission, eviction, hits, active leaders and retiring copies. The
readers need not produce the same schedule. D1 must additionally match
serial replay exactly. The check rejects a corrupted order and a bad page
during parallel service. Validation includes one diagnostic D4 cell.
Observed simultaneous outstanding loads are distinct from parallel
device operations.

To fit the full flight pool at the same effective capacity, this revision
uses 16-bit list links and 16-byte slots. The initial result below used
32-byte Blood slots and remains a separate historical observation.

## Initial Windows result

Rust 1.101.0 and Blood 0.0.25 passed nine hand cases, 30 collision
traces and nine invalid-input checks. All 12 primary workloads, five
policies and three budgets produced identical per-request decisions
at both capacities, twice. This covers 360 rows and 53,030,400 requests
per implementation per pass including warmup. An independent build on the second physical Windows host at 3cfb86b
reproduced the file byte for byte. The LF JSONL digest was
`2ad427dafe12dcadf9972fc2bac029d3fa4458e5355b24c6f25d4f9d2e057afe`.

| Policy family | Rust slots at 16 / 24 / 32 MiB | Blood slots at 16 / 24 / 32 MiB |
| --- | --- | --- |
| LRU, CLOCK, Q2 | 2019 / 3037 / 4055 | 2024 / 3044 / 4064 |
| Second, weigh-3 | 2011 / 3029 / 4047 | 2022 / 3042 / 4062 |

For repeat at 32 MiB both simulators predict 134,602,752 requested
bytes with weigh-3 at 4047 slots and 133,054,464 at 4062 slots. The
difference is entirely reproducible within either language by changing
capacity alone. No file, device, timing or replacement claim follows.
