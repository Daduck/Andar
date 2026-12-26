# Contributing to AndarDB

Use English and synthetic fixtures. Keep local measurements under runs/ and private material outside the checkout. Never use a running database as a test target.

Keep changes small. Review staged paths and content. Run cargo fmt --check, cargo clippy --workspace --all-targets -- -D warnings, cargo test --workspace and the documented demo. Preserve Cargo.lock. Record dependency source, version and license.

State the hypothesis and budget before measuring. Retain losses and failures. Separate simulated requests, file reads and device traffic. Update the decisions and backlog when assumptions change.
