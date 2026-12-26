mod file;
mod report;
mod study_replay;
use andar_bench::{
    environment,
    replay::replay,
    workload::{self, Case, Profile},
};
use andar_core::{PAGE, cache::Policy};
use serde_json::{Value, json};
use std::{
    env, fs,
    io::{self, Error},
    path::Path,
};

const LIMIT: u64 = 64 << 20;
fn manifest(p: Profile, seed: u64) -> Value {
    json!({"format":1,"generator":1,"rng":"SplitMix64","page_bytes":PAGE,"pages":p.half*2,
        "profile":p.name,"seed":seed,"slots":p.slots,"mode":"simulation","warm_points":p.warm(),
        "method":"one source read per miss, equal page slots, no prefetch"})
}

fn simulate(dir: &Path, p: Profile, seed: u64, create: bool) -> io::Result<String> {
    let mut report = report::Report::new(p, seed);
    for case in Case::ALL {
        let path = dir.join(case.name());
        if create {
            let (trace, oracle) = workload::encode(p, seed, case);
            fs::write(path.with_extension("trace"), trace)?;
            fs::write(path.with_extension("oracle"), oracle)?;
        }
        let trace = workload::decode(
            p,
            seed,
            case,
            &fs::read(path.with_extension("trace"))?,
            &fs::read(path.with_extension("oracle"))?,
        )?;
        let mut group = Vec::new();
        for policy in Policy::ALL {
            group.push(replay(p, case, policy, &trace)?);
        }
        report.add(p, &group);
    }
    report.html.push_str("</main></html>");
    for (name, data) in report.artifacts() {
        let path = dir.join(name);
        if create {
            fs::write(path, data)?;
        } else if fs::read(path)? != data.as_bytes() {
            return Err(Error::other(format!("{name} differs from replay")));
        }
    }
    Ok(report.summary)
}

fn demo(dir: &Path, p: Profile, seed: u64) -> io::Result<()> {
    let environment = environment::prepare(dir, LIMIT)?;
    let path = dir.join("failures.jsonl");
    fs::write(&path, "")?;
    let run = json!({"input":manifest(p,seed),"environment":environment});
    fs::write(dir.join("run.json"), serde_json::to_string_pretty(&run)?)?;
    if let Err(e) = simulate(dir, p, seed, true) {
        fs::write(
            path,
            json!({"step":"replay","error":e.to_string()}).to_string(),
        )?;
        return Err(e);
    }
    println!("Created {}", dir.join("report.html").display());
    Ok(())
}

fn saved(dir: &Path) -> io::Result<(Profile, u64)> {
    let run = environment::saved(dir, LIMIT)?;
    let input = &run["input"];
    let profile = Profile::parse(input["profile"].as_str().unwrap_or_default())?;
    let seed = input["seed"].as_u64().ok_or(Error::other("missing seed"))?;
    if run.as_object().is_none_or(|r| r.len() != 2)
        || *input != manifest(profile, seed)
        || fs::metadata(dir.join("failures.jsonl"))?.len() != 0
    {
        return Err(Error::other("invalid run metadata or recorded failures"));
    }
    Ok((profile, seed))
}

fn compare(dir: &Path, policies: &str) -> io::Result<()> {
    let (p, seed) = saved(dir)?;
    let summary = simulate(dir, p, seed, false)?;
    let names: Vec<_> = policies.split(',').collect();
    if names
        .iter()
        .any(|name| !Policy::ALL.iter().any(|p| p.name() == *name))
    {
        return Err(Error::other("unknown policy"));
    }
    let mut lines = summary.lines();
    println!("{}", lines.next().ok_or(Error::other("missing header"))?);
    let mut seen = std::collections::BTreeSet::new();
    for line in lines {
        let fields: Vec<_> = line.split(',').collect();
        if fields.len() != 11 || !seen.insert((fields[0], fields[1])) {
            return Err(Error::other("invalid summary"));
        }
        if names.contains(&fields[1]) {
            println!("{line}");
        }
    }
    for case in Case::ALL {
        for policy in Policy::ALL {
            if !seen.contains(&(case.name(), policy.name())) {
                return Err(Error::other("incomplete summary"));
            }
        }
    }
    Ok(())
}

fn main() -> io::Result<()> {
    // The local worker holds the sole write end of this pipe. If it dies
    // during a trial, stop even when a page read is still in progress.
    if env::var_os("ANDAR_WATCH_WORKER").is_some() {
        std::thread::Builder::new()
            .name("worker-watch".into())
            .spawn(|| {
                use io::Read;
                let _ = io::stdin().read(&mut [0u8]);
                std::process::exit(75);
            })?;
    }
    let args: Vec<_> = env::args().skip(1).collect();
    if args.is_empty() || matches!(args[0].as_str(), "--help" | "-h") {
        println!(
            "AndarDB storage lab
  demo    --out DIR [--profile small|tiny] [--seed 42]   Simulate five workloads
  file    --out DIR [--profile small|tiny] [--seed 42]   Create and test a snapshot
  verify  --run DIR                                      Check a demo or file run
  compare --run DIR [--policies lru,clock,scan-resistant] Read a demo summary
  codec   --run DIR                                      Test LZ4 on a file run"
        );
        return Ok(());
    }
    // The coordinator hashes these exact generator bytes before dispatch.
    if let [command, profile, seed, mode] = args.as_slice()
        && command == "__inputs"
    {
        use io::Write;
        let p = Profile::parse(profile)?;
        let seed = seed.parse().map_err(Error::other)?;
        if let Some(name) = mode.strip_prefix("study:") {
            let (trace, oracle) = workload::study::encode(p, seed, name)?;
            let mut out = io::stdout().lock();
            out.write_all(&trace)?;
            out.write_all(&oracle)?;
            return out.flush();
        }
        let cases: &[Case] = match mode.as_str() {
            "simulation" => &Case::ALL,
            "buffered" => &[Case::Mixed],
            _ => return Err(Error::other("unknown measurement layer")),
        };
        let mut out = io::stdout().lock();
        for case in cases {
            let (trace, oracle) = workload::encode(p, seed, *case);
            out.write_all(&trace)?;
            out.write_all(&oracle)?;
        }
        return out.flush();
    }
    if let [command, profile, name] = args.as_slice()
        && command == "__screen"
    {
        return study_replay::screen(Profile::parse(profile)?, name);
    }
    if args.first().is_some_and(|s| s == "__reuse") {
        return study_replay::reuse(&args[1..]);
    }
    if args.first().is_some_and(|s| s == "__preflight") {
        return file::preflight(&args[1..]);
    }
    if args.first().is_some_and(|s| s == "__simulate") {
        return study_replay::run(&args[1..]);
    }
    if args == ["__resources"] {
        let layout: std::collections::BTreeMap<_, _> = andar_core::reader::Reader::layout_sizes()
            .into_iter()
            .collect();
        let before = file::metrics();
        let mut pages = vec![0u8; 32 << 20];
        for chunk in pages.chunks_mut(4096) {
            chunk[0] = 1;
        }
        for _ in 0..8 {
            std::hint::black_box(pages.iter().map(|&b| u64::from(b)).sum::<u64>());
        }
        let live = file::metrics();
        drop(pages);
        let after = file::metrics();
        println!(
            "{}",
            json!({"layout":layout,"before":before,"live":live,"after":after})
        );
        return Ok(());
    }
    if args == ["identity"] {
        println!("{}", environment::identity()?);
        return Ok(());
    }
    if args.first().is_some_and(|s| s == "__prepare") {
        return file::prepare(&args[1..]);
    }
    if args.first().is_some_and(|s| s == "__epochs") {
        return file::epochs(&args[1..]);
    }
    if args.first().is_some_and(|s| s == "__trial") {
        return file::trial(&args[1..]);
    }
    let mut options = std::collections::BTreeMap::new();
    for pair in args.get(1..).unwrap_or_default().chunks(2) {
        if pair.len() != 2 || options.insert(pair[0].as_str(), pair[1].as_str()).is_some() {
            return Err(Error::other("expected unique option/value pairs"));
        }
    }
    let command = args.first().map(String::as_str).unwrap_or_default();
    let valid: &[&str] = match command {
        "demo" | "file" => &["--out", "--profile", "--seed"],
        "verify" | "codec" => &["--run"],
        "compare" => &["--run", "--policies"],
        _ => {
            return Err(Error::other(
                "usage: demo|file --profile small --seed 42 --out DIR | verify|codec --run DIR | compare --run DIR --policies lru,clock,scan-resistant",
            ));
        }
    };
    if options.keys().any(|k| !valid.contains(k)) {
        return Err(Error::other("unknown option"));
    }
    let dir = Path::new(
        options
            .get(valid[0])
            .ok_or(Error::other("missing directory"))?,
    );
    match command {
        "demo" | "file" => (if command == "file" { file::bench } else { demo })(
            dir,
            Profile::parse(options.get("--profile").unwrap_or(&"small"))?,
            options
                .get("--seed")
                .unwrap_or(&"42")
                .parse()
                .map_err(|_| Error::other("invalid seed"))?,
        ),
        "codec" => file::codec::compare(dir),
        "verify" => {
            let run: Value = serde_json::from_slice(&fs::read(dir.join("run.json"))?)?;
            if run["mode"] == "buffered file" {
                return file::verify(dir);
            }
            let (p, seed) = saved(dir)?;
            simulate(dir, p, seed, false)?;
            println!("Verified all traces, answers and logical results.");
            Ok(())
        }
        _ => compare(
            dir,
            options
                .get("--policies")
                .unwrap_or(&"lru,clock,scan-resistant"),
        ),
    }
}
