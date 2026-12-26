use std::{fs, process::Command};

#[test]
fn file_matrix_and_corruption() {
    let root = std::env::temp_dir().join(format!(
        "andar-matrix-{}-{}",
        std::process::id(),
        std::time::SystemTime::now()
            .duration_since(std::time::UNIX_EPOCH)
            .unwrap()
            .as_nanos()
    ));
    let run = |args: &[&str]| {
        Command::new(env!("CARGO_BIN_EXE_andar-bench"))
            .args(args)
            .arg(&root)
            .output()
            .unwrap()
    };
    let result = run(&["file", "--profile", "tiny", "--out"]);
    assert!(
        result.status.success(),
        "{}",
        String::from_utf8_lossy(&result.stderr)
    );
    let results = fs::read_to_string(root.join("results.jsonl")).unwrap();
    let rows: Vec<serde_json::Value> = results
        .lines()
        .map(|line| serde_json::from_str(line).unwrap())
        .collect();
    assert_eq!(rows.len(), 15);
    for row in &rows {
        let all = &row["all"];
        assert_eq!(all["requests"], 1256);
        assert_eq!(row["B"]["file_reads"], 256);
        assert_eq!(
            all["file_reads"].as_u64().unwrap()
                + all["cache_hits"].as_u64().unwrap()
                + all["shared"].as_u64().unwrap(),
            1256
        );
        assert!(row["cache_bytes"].as_u64().unwrap() <= 262144);
        assert!(row["device_bytes"].is_null());
        assert!(
            all["p50_ns"].as_u64() <= all["p95_ns"].as_u64()
                && all["p95_ns"].as_u64() <= all["p99_ns"].as_u64()
        );
    }
    assert!(run(&["verify", "--run"]).status.success());
    let path = root.join("results.jsonl");
    fs::write(
        &path,
        results.lines().take(14).collect::<Vec<_>>().join("\n"),
    )
    .unwrap();
    assert!(!run(&["verify", "--run"]).status.success());
    fs::write(
        &path,
        results.replacen("\"cache_bytes\":", "\"cache_bytes\":99999999,\"other\":", 1),
    )
    .unwrap();
    assert!(!run(&["verify", "--run"]).status.success());
    for (field, value) in [
        ("/seconds", "-1"),
        ("/A/requests_per_second", "-1"),
        ("/B/requests_per_second", "17.0"),
        ("/device_bytes", "0"),
        ("/os_cache_hits", "20"),
        ("/warm_seconds", "0"),
        ("/cpu_seconds", "-1"),
        ("/peak_rss_bytes", "0"),
        ("/A/p99_ns", "1000000000000"),
    ] {
        let mut changed = rows[0].clone();
        *changed.pointer_mut(field).unwrap() = serde_json::from_str(value).unwrap();
        fs::write(
            &path,
            results.replacen(results.lines().next().unwrap(), &changed.to_string(), 1),
        )
        .unwrap();
        assert!(
            !run(&["verify", "--run"]).status.success(),
            "accepted {field}"
        );
    }
    fs::write(path, results).unwrap();
    for depth in ["1", "16"] {
        let path = root.join(format!("order-{depth}.csv"));
        let observed = Command::new(env!("CARGO_BIN_EXE_andar-bench"))
            .arg("__trial")
            .arg(&root)
            .args(["tiny", "42", "scan-resistant", depth])
            .arg(&path)
            .output()
            .unwrap();
        assert!(
            observed.status.success(),
            "{}",
            String::from_utf8_lossy(&observed.stderr)
        );
        let trial: serde_json::Value = serde_json::from_slice(&observed.stdout).unwrap();
        let stats = &trial["diagnosis"];
        assert_eq!(stats["original"]["scan_admissions"], 7);
        assert_eq!(stats["actual"]["reads"], trial["all"]["file_reads"]);
        assert_eq!(stats["actual"]["followers"], trial["all"]["shared"]);
        assert_eq!(fs::read_to_string(path).unwrap().lines().count(), 1457);
        if depth == "1" {
            assert_eq!(stats["original"], stats["actual"]);
            assert_eq!(stats["lookup"], stats["dispatch"]);
        }
    }
    let codec = run(&["codec", "--run"]);
    assert!(codec.status.success());
    assert_eq!(String::from_utf8(codec.stdout).unwrap().lines().count(), 2);
    let path = root.join("pages.andar");
    let mut file = fs::read(&path).unwrap();
    // The full scan must visit this page even if no A lookup touches block zero.
    file[32 + 256 * 8200 + 101] ^= 1;
    fs::write(&path, file).unwrap();
    let damaged = run(&["verify", "--run"]);
    assert!(!damaged.status.success());
    assert!(
        String::from_utf8_lossy(&damaged.stderr)
            .contains("checksum mismatch at Key { dataset: 2, relation: 1, block: 0 }")
    );
    fs::remove_dir_all(root).unwrap();
}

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
    let path = root.join("run.json");
    let original = fs::read(&path).unwrap();
    let mut run: serde_json::Value = serde_json::from_slice(&original).unwrap();
    run["environment"]["commit"] = "wrong-revision".into();
    run["environment"]["dirty"] = false.into();
    fs::write(&path, serde_json::to_vec_pretty(&run).unwrap()).unwrap();
    assert!(!call(&verify), "accepted false revision");
    fs::write(path, original).unwrap();
    let path = root.join("summary.csv");
    let original = fs::read_to_string(&path).unwrap();
    fs::write(
        &path,
        original.replacen("alone,lru,1000,", "alone,lru,1,", 1),
    )
    .unwrap();
    assert!(!call(&["compare", "--run"]), "displayed unchecked counts");
    fs::write(path, original).unwrap();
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
