# 5c · Linux guest results

**Decision.** Keep the portable buffered reader. Smaller direct requests
are a useful lead on this filesystem only. Do not select a new format or
claim lower physical device traffic or latency. This is one Windows
x86-64 host with a Linux guest for all counters. A second host verified
the portable file on ARM64. Independent device evidence remains open.

## Buffered and direct

The [initial protocol](io-study.md) ran at `628665b` in a clean clone
using Rust 1.101.0, an isolated ext4 volume and the pinned PostgreSQL
image as a Linux runtime. No SQL ran in these containers. Each pass
verified all 8,192 records, including the final short envelope at EOF.
The ordinary v1 reader first checked the generated file. Linux and native
Windows independently produced SHA-256
`78783c9fa45f01a129397deb542337b8e5a78a6b0d5925cdb9cde34fd4dbf1ac`.

The independent Apple Silicon run at `5337f52` built the same portable
generator offline with Rust 1.101.0 for aarch64-apple-darwin. A CRLF
in the archive checksum list stopped the first preflight before build.
With LF the same source archive verified and the job exited successfully.
The newly generated 67,174,432-byte file matched the digest above on
the worker and after retrieval. Direct byte comparison with the Windows
file also passed. No Linux direct I/O or timing claim extends to macOS.

The inode reported 4-byte memory and 512-byte offset alignment. An
unaligned offset returned EINVAL. Both initial arms requested 96 MiB
per 64 MiB payload pass because the 8,200-byte records begin at offset
32 and the probe rounds both ends to 4 KiB. The ordinary buffered
reader does not request these envelopes. The measured difference
isolates the file flag at that rounding.

* At 48 MiB, direct charged a median 25.26–32.63 MiB **more** across
  the four cells. The biggest absolute A/A difference was 9.56 MiB.
  Linux recorded 32,172 memory.max events. No OOM occurred.
* At 160 MiB, every warm buffered pass charged zero new read bytes
  and every direct pass charged 96 MiB. Percentage change is undefined.
  The higher cap had zero memory.max events. Swap was disabled throughout.
* Both counter families agreed on direction in all eight cells. Their
  individual deltas did not always match. The largest absolute difference
  between process and cgroup readings on one pass was 96 KiB. Neither
  counter establishes host SSD reads. Scheduling and read-ahead remain
  possible contributors.

## Direct width

After discovering the alignment, the [separate follow-up](io-width.md)
ran at `ff99687`. With a 160 MiB cap the 512-byte direct envelope read
68 MiB instead of 96 MiB across all 20 pairs. Each counter reported
+29.17% savings, with zero A/A spread. This supports smaller requests
on this guest. It leaves 4 MiB beyond the 64 MiB payload and does not
establish an advantage over a warm buffered pass. No other filesystem
or alignment is qualified.

## All paired read differences

Values are reference minus candidate in MiB, rounded to three decimals.
Positive favors the candidate. A/A is absolute. B compares buffered with
direct at 4 KiB. W compares 4 KiB direct with 512-byte direct. Scan and
permutation use strides 1 and 4051. The five deltas follow seed order.
Each row reports inclusive quartiles. No failed members or exclusions.

| Study | Cap | Depth | Stride | Counter | A/A | Five differences | Median [Q1, Q3] |
|---|---:|---:|---:|---|---:|---|---|
| B | 48 | 1 | 1 | process | 0.145 | -32.129, -32.305, -32.523, -32.719, -32.852 | -32.523 [-32.719, -32.305] |
| B | 48 | 1 | 1 | guest | 0.145 | -32.129, -32.305, -32.523, -32.719, -32.852 | -32.523 [-32.719, -32.305] |
| B | 48 | 1 | 4051 | process | 5.941 | -31.746, -30.863, -30.367, -31.566, -31.867 | -31.566 [-31.746, -30.863] |
| B | 48 | 1 | 4051 | guest | 6.008 | -31.812, -30.797, -30.367, -31.500, -31.801 | -31.500 [-31.801, -30.797] |
| B | 48 | 16 | 1 | process | 9.559 | -32.730, -32.402, -32.258, -32.695, -32.625 | -32.625 [-32.695, -32.402] |
| B | 48 | 16 | 1 | guest | 9.559 | -32.676, -32.402, -32.258, -32.695, -32.531 | -32.531 [-32.676, -32.402] |
| B | 48 | 16 | 4051 | process | 1.410 | -24.969, -25.262, -23.418, -25.375, -25.863 | -25.262 [-25.375, -24.969] |
| B | 48 | 16 | 4051 | guest | 1.410 | -24.969, -25.262, -23.383, -25.383, -25.859 | -25.262 [-25.383, -24.969] |
| B | 160 | 1 | 1 | process | 0.000 | -96.000, -96.000, -96.000, -96.000, -96.000 | -96.000 [-96.000, -96.000] |
| B | 160 | 1 | 1 | guest | 0.000 | -96.000, -96.000, -96.000, -96.000, -96.000 | -96.000 [-96.000, -96.000] |
| B | 160 | 1 | 4051 | process | 0.000 | -96.000, -96.000, -96.000, -96.000, -96.000 | -96.000 [-96.000, -96.000] |
| B | 160 | 1 | 4051 | guest | 0.000 | -96.000, -96.000, -96.000, -96.000, -96.000 | -96.000 [-96.000, -96.000] |
| B | 160 | 16 | 1 | process | 0.000 | -96.000, -96.000, -96.000, -96.000, -96.000 | -96.000 [-96.000, -96.000] |
| B | 160 | 16 | 1 | guest | 0.000 | -96.000, -96.000, -96.000, -96.000, -96.000 | -96.000 [-96.000, -96.000] |
| B | 160 | 16 | 4051 | process | 0.000 | -96.000, -96.000, -96.000, -96.000, -96.000 | -96.000 [-96.000, -96.000] |
| B | 160 | 16 | 4051 | guest | 0.000 | -96.000, -96.000, -96.000, -96.000, -96.000 | -96.000 [-96.000, -96.000] |
| W | 160 | 1 | 1 | process | 0.000 | 28.000, 28.000, 28.000, 28.000, 28.000 | 28.000 [28.000, 28.000] |
| W | 160 | 1 | 1 | guest | 0.000 | 28.000, 28.000, 28.000, 28.000, 28.000 | 28.000 [28.000, 28.000] |
| W | 160 | 1 | 4051 | process | 0.000 | 28.000, 28.000, 28.000, 28.000, 28.000 | 28.000 [28.000, 28.000] |
| W | 160 | 1 | 4051 | guest | 0.000 | 28.000, 28.000, 28.000, 28.000, 28.000 | 28.000 [28.000, 28.000] |
| W | 160 | 16 | 1 | process | 0.000 | 28.000, 28.000, 28.000, 28.000, 28.000 | 28.000 [28.000, 28.000] |
| W | 160 | 16 | 1 | guest | 0.000 | 28.000, 28.000, 28.000, 28.000, 28.000 | 28.000 [28.000, 28.000] |
| W | 160 | 16 | 4051 | process | 0.000 | 28.000, 28.000, 28.000, 28.000, 28.000 | 28.000 [28.000, 28.000] |
| W | 160 | 16 | 4051 | guest | 0.000 | 28.000, 28.000, 28.000, 28.000, 28.000 | 28.000 [28.000, 28.000] |

## Reproduce

Use a clean checkout, the pinned image already present on a native
Linux Docker daemon with cgroup v2, Rust stable and a Linux C compiler
with statx headers. The helper is specific to the experiment. No change
to Cargo.lock or the Rust core is needed. Serialize all steps. Use the
initial revision for the original binary and the follow-up revision for
the width experiment. A later checkout supports both schedules.

```sh
mkdir -p runs/bin
cc -O2 -Wall -Wextra -Werror bench/io/geometry.c -o runs/bin/geometry
cargo test --locked --example io_probe
cargo build --locked --release --example io_probe
cp target/release/examples/io_probe runs/bin/io_probe
python -m lab.io_study runs/io --run runs/bin
python -m lab.io_study runs/io
python -m lab.io_study runs/width --width --run runs/bin
python -m lab.io_study runs/width --width
```

For Windows with WSL2 build both Linux binaries inside the guest, then
run the Python steps from Windows against the local Linux daemon. The
runner streams those two trusted binaries into the disposable volume.
Keep the binary hashes and private logs with the checkout. The commands
without `--run` check receipts and rebuild the observations offline.
Both exports were reproduced byte for byte. Counter values need not
repeat between fresh containers.

For an independent portable oracle build the same example locally,
create an empty directory under runs and execute the built binary there
without arguments. Compare the SHA-256 of `fixture` with the value
above. Do not transfer a prior file or compare raw cross-host timings.
