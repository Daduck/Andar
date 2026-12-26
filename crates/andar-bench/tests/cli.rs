use std::{fs, process::Command};

#[test]
fn roundtrip_and_fail_closed() {
    let root = std::env::temp_dir().join(format!(
        "andar-cli-{}-{}",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    let call = |args: &[&str]| {
        Command::new(env!("CARGO_BIN_EXE_andar-bench"))
            .args(args)
            .arg(&root)
            .output()
            .unwrap()
            .status
            .success()
    };
    let demo = ["demo", "--profile", "tiny", "--seed", "42", "--out"];
    assert!(call(&demo));
    assert!(!call(&demo));
    assert!(call(&["compare", "--policies", "clock", "--run"]));
    assert!(!call(&["compare", "--policies", "bogus", "--run"]));
    let verify = ["verify", "--run"];
    assert!(call(&verify));
    for name in [
        "results.jsonl",
        "summary.csv",
        "mixed.trace",
        "alone.oracle",
        "report.html",
        "run.json",
    ] {
        let path = root.join(name);
        let bytes = fs::read(&path).unwrap();
        fs::write(&path, &bytes[1..]).unwrap();
        assert!(!call(&verify));
        fs::write(path, bytes).unwrap();
    }
    assert!(call(&verify));
    fs::remove_dir_all(root).unwrap();
}
