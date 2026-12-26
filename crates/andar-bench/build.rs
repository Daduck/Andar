use std::{env, process::Command};

fn output(program: &str, args: &[&str]) -> Option<String> {
    let out = Command::new(program).args(args).output().ok()?;
    out.status
        .success()
        .then(|| String::from_utf8_lossy(&out.stdout).trim().to_owned())
}

// A later checkout must not relabel an already built evaluator.
fn main() {
    for source in [
        "src",
        "build.rs",
        "Cargo.toml",
        "../andar-core",
        "../../policies",
        "../../Cargo.toml",
        "../../Cargo.lock",
    ] {
        println!("cargo:rerun-if-changed={source}");
    }
    let mut watch = vec!["HEAD".to_string()];
    if let Some(branch) = output("git", &["symbolic-ref", "-q", "HEAD"]) {
        watch.push(branch);
    }
    for path in watch {
        if let Some(file) = output("git", &["rev-parse", "--git-path", &path]) {
            println!("cargo:rerun-if-changed={file}");
        }
    }
    let head = output("git", &["rev-parse", "HEAD"]).unwrap_or_default();
    let dirty = output("git", &["status", "--porcelain"]).is_none_or(|s| !s.is_empty());
    let rustc = output(&env::var("RUSTC").unwrap(), &["-V"]).unwrap();
    println!("cargo:rustc-env=ANDAR_COMMIT={head}");
    println!("cargo:rustc-env=ANDAR_DIRTY={dirty}");
    println!("cargo:rustc-env=ANDAR_RUSTC={rustc}");
    for var in ["PROFILE", "TARGET", "OPT_LEVEL"] {
        println!("cargo:rustc-env=ANDAR_{var}={}", env::var(var).unwrap());
    }
}
