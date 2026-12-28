# Third-party inventory

Cargo.lock pins versions, checksums and crates.io sources. The engine is
standard-library only. The CLI uses serde_json for machine-readable results.

| Crate | Version | License |
|---|---|---|
| serde_json | 1.0.157 | MIT or Apache-2.0 |
| [lz4_flex](https://github.com/pseitz/lz4_flex) (block codec only) | 1.0.0 | MIT |
| serde, serde_core, serde_derive | 1.0.230 | MIT or Apache-2.0 |
| itoa | 1.0.19 | MIT or Apache-2.0 |
| memchr | 2.8.4 | Unlicense or MIT |
| zmij | 1.0.23 | MIT |
| proc-macro2 | 1.0.108 | MIT or Apache-2.0 |
| quote | 1.0.47 | MIT or Apache-2.0 |
| syn | 3.0.10 | MIT or Apache-2.0 |
| unicode-ident | 1.0.27 | (MIT or Apache-2.0) and Unicode-3.0 |

The local coordinator uses the existing Python 3.10+ runtime and standard
library SQLite support. The website has no external runtime dependencies.
The optional private pool uses the system [OpenSSL](https://github.com/openssl/openssl)
CLI for certificate creation (Windows 4.0.0, Ubuntu 3.0.13, Apache-2.0)
and Python's standard TLS client and server. No key is bundled.
Optional browser verification used [Playwright CLI](https://github.com/microsoft/playwright-cli)
0.1.27 (Apache-2.0) from npm. It is not bundled.

The optional 4g investigation uses [Blood v0.0.25](https://github.com/anomalyco/blood/releases/tag/v0.0.25)
(MIT) and [LLVM 20.1.8](https://github.com/llvm/llvm-project/releases/tag/llvmorg-20.1.8)
(Apache-2.0 with LLVM exceptions) on Windows. Neither is required by Rust.

The optional 5a ARM64 environment used
[Lima 2.3.2](https://github.com/lima-vm/lima/releases/tag/v2.3.2)
([Apache-2.0](https://github.com/lima-vm/lima/blob/v2.3.2/LICENSE))
to host a disposable Linux guest. A compatible native Docker engine
suffices for the experiment.

See [SQL control](bench/postgres/README.md) for the external PostgreSQL image.
No dependency source or executable is vendored. Include upstream notices when distributing binaries.
