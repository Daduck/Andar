pub mod codec;
mod order;
use andar_bench::{
    environment,
    workload::{self, Case, Event, Profile},
};
use andar_core::{
    Key, PAGE,
    cache::Policy,
    reader::{Access, Reader, Timeline},
    store::{Layout, Page, Snapshot},
};
use serde_json::{Value, json};
use std::{
    fs,
    io::{self, Error, Write},
    path::Path,
    process::Command,
    sync::atomic::{AtomicUsize, Ordering},
    thread,
    time::Instant,
};

fn word(seed: u64, key: Key, position: usize) -> [u8; 8] {
    // Alternating constant, short-run and high-entropy pages.
    let index = match key.block % 3 {
        0 => 0,
        1 => position / 16,
        _ => position,
    };
    let mut x = (seed ^ workload::identity(key))
        .wrapping_add((index as u64).wrapping_mul(0x9e3779b97f4a7c15));
    x = (x ^ (x >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
    x = (x ^ (x >> 27)).wrapping_mul(0x94d049bb133111eb);
    (x ^ (x >> 31)).to_le_bytes()
}
fn payload(seed: u64, key: Key) -> Page {
    let mut page = [0; PAGE];
    for (i, dest) in page.as_chunks_mut::<8>().0.iter_mut().enumerate() {
        *dest = word(seed, key, i);
    }
    page
}
fn validate(seed: u64, key: Key, page: &Page) -> io::Result<()> {
    for (i, bytes) in page.as_chunks::<8>().0.iter().enumerate() {
        if *bytes != word(seed, key, i) {
            return Err(Error::other(format!("wrong bytes for {key:?} at word {i}")));
        }
    }
    Ok(())
}

enum Engine {
    Direct(Snapshot),
    Cached(Box<Reader>),
    Short(Box<Reader>),
}
impl Engine {
    fn open(dir: &Path, layout: Layout, name: &str, budget: usize) -> io::Result<Self> {
        let file = Snapshot::open(&dir.join("pages.andar"), layout)?;
        if name == "direct" {
            return Ok(Self::Direct(file));
        }
        if name == "short-lru" {
            return Ok(Self::Short(Box::new(Reader::new(
                file,
                Policy::Lru,
                budget,
            )?)));
        }
        let policy = Policy::named(name).ok_or(Error::other("unknown policy"))?;
        Ok(Self::Cached(Box::new(Reader::new(file, policy, budget)?)))
    }
    fn read(&self, key: Key) -> io::Result<(Page, Access)> {
        match self {
            Self::Direct(s) => Ok((s.read(key)?, Access::Source)),
            Self::Cached(r) => r.read(key),
            Self::Short(r) => r.read_short(key),
        }
    }
    fn allocation(&self) -> (usize, usize) {
        match self {
            Self::Direct(_) => (0, 0),
            Self::Cached(r) | Self::Short(r) => r.allocation(),
        }
    }
}

struct Sample {
    db: u32,
    ns: u64,
    access: Access,
}

#[derive(Default)]
struct Batch {
    samples: Vec<Sample>,
    rows: Vec<order::Record>,
    first: Option<Instant>,
    last: Option<Instant>,
}
fn execute(
    engine: &Engine,
    events: &[Event],
    depth: usize,
    check: Option<u64>,
    clock: Option<&Timeline>,
) -> io::Result<Batch> {
    let next = AtomicUsize::new(0);
    thread::scope(|scope| {
        let mut jobs = Vec::new();
        for _ in 0..depth {
            jobs.push(scope.spawn(|| -> io::Result<Batch> {
                let mut batch = Batch::default();
                batch.samples.reserve(events.len() / depth);
                if clock.is_some() {
                    batch.rows.reserve(events.len() / depth);
                }
                while let Some(event) = events.get(next.fetch_add(1, Ordering::Relaxed)) {
                    let start = Instant::now();
                    let (page, access) = match clock {
                        None => engine.read(event.key),
                        Some(t) => order::observe(engine, *event, t, &mut batch.rows),
                    }
                    .map_err(|e| {
                        Error::new(e.kind(), format!("read {} {:?}: {e}", event.seq, event.key))
                    })?;
                    std::hint::black_box(&page);
                    let end = Instant::now();
                    let ns = end.duration_since(start).as_nanos() as u64;
                    if event.key.dataset == 2 {
                        batch.first.get_or_insert(start);
                        batch.last = Some(end);
                    }
                    if let Some(seed) = check {
                        validate(seed, event.key, &page)?;
                    }
                    batch.samples.push(Sample {
                        db: event.key.dataset,
                        ns,
                        access,
                    });
                }
                Ok(batch)
            }));
        }
        let mut batch = Batch::default();
        for job in jobs {
            let b = job.join().map_err(|_| Error::other("reader panicked"))??;
            batch.samples.extend(b.samples);
            batch.rows.extend(b.rows);
            batch.first = batch.first.into_iter().chain(b.first).min();
            batch.last = batch.last.max(b.last);
        }
        if batch.samples.len() != events.len() {
            return Err(Error::other("incomplete trial"));
        }
        Ok(batch)
    })
}

// Darwin reports the process high-water mark in bytes. Use the process's
// own counters, so a reader dropped between epochs still contributes.
#[cfg(target_os = "macos")]
pub(crate) fn metrics() -> (Option<f64>, Option<u64>) {
    // Darwin LP64 sys/resource.h, RUSAGE_SELF. Keep this ABI local to
    // the benchmark. The storage engine contains no native bindings.
    #[repr(C)]
    #[derive(Default)]
    struct Timeval {
        seconds: i64,
        micros: i32,
    }
    #[repr(C)]
    #[derive(Default)]
    struct Usage {
        user: Timeval,
        system: Timeval,
        max_rss: i64,
        rest: [i64; 13],
    }
    const _: () = assert!(size_of::<Usage>() == 144);
    unsafe extern "C" {
        fn getrusage(who: i32, usage: *mut Usage) -> i32;
    }
    let mut usage = Usage::default();
    // SAFETY: usage has the Darwin rusage layout, is writable for this
    // call and the kernel retains no pointer after returning.
    if unsafe { getrusage(0, &mut usage) } != 0 || usage.max_rss <= 0 {
        return (None, None);
    }
    let cpu = (usage.user.seconds + usage.system.seconds) as f64
        + f64::from(usage.user.micros + usage.system.micros) / 1_000_000.;
    (Some(cpu), Some(usage.max_rss as u64))
}

#[cfg(not(target_os = "macos"))]
pub(crate) fn metrics() -> (Option<f64>, Option<u64>) {
    let python = if cfg!(windows) { "python" } else { "python3" };
    Command::new(python)
        .args([
            "-I",
            "-c",
            include_str!("metrics.py"),
            &std::process::id().to_string(),
        ])
        .output()
        .ok()
        .and_then(|out| serde_json::from_slice(&out.stdout).ok())
        .unwrap_or_default()
}

fn summarize(samples: &[Sample], db: u32, seconds: f64) -> Value {
    let mut times = Vec::new();
    let (mut reads, mut hits, mut shared) = (0u64, 0u64, 0u64);
    for s in samples.iter().filter(|s| db == 0 || s.db == db) {
        times.push(s.ns);
        match s.access {
            Access::Hit => hits += 1,
            Access::Source => reads += 1,
            Access::Shared => shared += 1,
        }
    }
    if times.is_empty() {
        return json!({"requests":0,"cache_hits":0,"file_reads":0,"shared":0,"requests_per_second":0.0,
                      "file_bytes":0,"p50_ns":0,"p95_ns":0,"p99_ns":0});
    }
    times.sort_unstable();
    let at = |n: usize| times[(n * times.len()).div_ceil(100) - 1];
    json!({"requests":times.len(),"cache_hits":hits,"file_reads":reads,"shared":shared,
        "requests_per_second":times.len() as f64/seconds,
        "file_bytes":reads*(PAGE+8) as u64,"p50_ns":at(50),"p95_ns":at(95),"p99_ns":at(99)})
}

fn events(dir: &Path, p: Profile, seed: u64) -> io::Result<Vec<Event>> {
    workload::decode(
        p,
        seed,
        Case::Mixed,
        &fs::read(dir.join("mixed.trace"))?,
        &fs::read(dir.join("mixed.oracle"))?,
    )
}

fn study_input(
    dir: &Path,
    p: Profile,
    seed: u64,
    name: &str,
    create: bool,
) -> io::Result<Vec<Event>> {
    let (trace, oracle) = workload::study::encode(p, seed, name)?;
    for (file, expected) in [("mixed.trace", trace), ("mixed.oracle", oracle)] {
        let path = dir.join(file);
        if create {
            fs::write(&path, &expected)?;
        }
        if fs::read(path)? != expected {
            return Err(Error::other("study input mismatch"));
        }
    }
    workload::study::trace(p, seed, name)
}

/// Extend a member by pooling whole measured request streams. A new
/// reader and the original warmup separate every two application caches.
pub fn epochs(args: &[String]) -> io::Result<()> {
    let [path, seed, name, depth, workload, count, settle] = args else {
        return Err(Error::other("expected epoch parameters"));
    };
    let p = Profile::SMALL;
    let seed = seed.parse().map_err(Error::other)?;
    let depth = depth.parse().map_err(Error::other)?;
    let count: usize = count.parse().map_err(Error::other)?;
    if !DEPTHS.contains(&depth)
        || ![1, 4, 16].contains(&count)
        || !matches!(settle.as_str(), "0" | "1")
    {
        return Err(Error::other("unsupported duration or depth"));
    }
    let dir = Path::new(path);
    let events = study_input(dir, p, seed, workload, false)?;
    let (warm, measured) = events.split_at(p.warm() as usize);
    let layout = Layout {
        generation: seed,
        half: p.half,
    };
    let open = || Engine::open(dir, layout, name, p.slots * PAGE);
    if settle == "1" {
        execute(&open()?, &events, depth, None, None)?;
    }
    let mut warmup = Vec::with_capacity(warm.len() * count);
    let mut samples = Vec::with_capacity(measured.len() * count);
    let mut seconds = 0.;
    let mut warm_seconds = 0.;
    let mut cpu = Some(0.);
    let mut scan = None;
    let mut allocation = (0, 0);
    for _ in 0..count {
        let engine = open()?;
        allocation = engine.allocation();
        if allocation.0 > p.slots * PAGE {
            return Err(Error::other("cache budget exceeded"));
        }
        let start = Instant::now();
        let pre = execute(&engine, warm, depth, None, None)?;
        warm_seconds += start.elapsed().as_secs_f64();
        warmup.extend(pre.samples);
        let (before, _) = metrics();
        let start = Instant::now();
        let batch = execute(&engine, measured, depth, None, None)?;
        seconds += start.elapsed().as_secs_f64();
        let (after, _) = metrics();
        cpu = cpu
            .zip(before.zip(after))
            .map(|(sum, (a, b))| sum + (b - a));
        if let Some((last, first)) = batch.last.zip(batch.first) {
            let duration = last.duration_since(first);
            if duration.is_zero() {
                return Err(Error::other("missing scan duration"));
            }
            scan = scan.max(Some(duration));
        }
        samples.extend(batch.samples);
    }
    let (allocated, slots) = allocation;
    let mut row = json!({"policy":name,"depth":depth,"seconds":seconds,"cpu_seconds":cpu,
      "scan_seconds":scan.map(|s|s.as_secs_f64()),"warm_seconds":warm_seconds,
      "epochs":count,"settled":settle=="1","cache_bytes":allocated,"slots":slots,
      "metadata_and_flights_bytes":allocated-slots*PAGE,
      "warmup":summarize(&warmup,0,warm_seconds),"all":summarize(&samples,0,seconds),
      "A":summarize(&samples,1,seconds),"B":summarize(&samples,2,seconds),
      "device_bytes":null,"os_cache_hits":null,"errors":0,"timeouts":0});
    row["peak_rss_bytes"] = json!(metrics().1);
    row["job"] = json!(std::env::var("ANDAR_JOB").map_err(Error::other)?);
    println!("{row}");
    Ok(())
}

// One fresh process per variant makes the process high-water mark meaningful.
pub fn trial(args: &[String]) -> io::Result<()> {
    let [path, profile, seed, name, depth, extra @ ..] = args else {
        return Err(Error::other("invalid trial"));
    };
    let dir = Path::new(path);
    let p = Profile::parse(profile)?;
    let seed = seed.parse().map_err(Error::other)?;
    let depth = depth.parse().map_err(Error::other)?;
    if ![1, 4, 16].contains(&depth) {
        return Err(Error::other("invalid depth"));
    }
    let (study, extra) = match extra {
        [flag, workload, rest @ ..] if flag == "--study" => (Some(workload.as_str()), rest),
        _ => (None, extra),
    };
    let log = match extra {
        [] => None,
        [path] => Some(Path::new(path)),
        _ => return Err(Error::other("invalid observation path")),
    };
    let clock = log.map(|_| Timeline::default());
    let layout = Layout {
        generation: seed,
        half: p.half,
    };
    let trace = match study {
        Some(name) => study_input(dir, p, seed, name, false)?,
        None => events(dir, p, seed)?,
    };
    let budget = p.slots * PAGE;
    let engine = Engine::open(dir, layout, name, budget)?;
    let (allocated, slots) = engine.allocation();
    if allocated > budget {
        return Err(Error::other("cache budget exceeded"));
    }
    let (warm, measured) = trace.split_at(p.warm() as usize);
    let start = Instant::now();
    let warmup = execute(&engine, warm, depth, None, clock.as_ref())?;
    let warm_seconds = start.elapsed().as_secs_f64();
    let (before, _) = metrics();
    let start = Instant::now();
    let samples = execute(&engine, measured, depth, None, clock.as_ref())?;
    let seconds = start.elapsed().as_secs_f64();
    let (after, peak) = metrics();
    let cpu = before.zip(after).map(|(a, b)| b - a);
    let scan = samples
        .last
        .zip(samples.first)
        .map(|(last, first)| last.duration_since(first).as_secs_f64());
    let mut row = json!({"policy":name,"scan_seconds":scan,"depth":depth,"seconds":seconds,"cpu_seconds":cpu,"peak_rss_bytes":peak,
        "cache_bytes":allocated,"slots":slots,"metadata_and_flights_bytes":allocated-slots*PAGE,
        "warmup":summarize(&warmup.samples,0,warm_seconds),"warm_seconds":warm_seconds,
        "all":summarize(&samples.samples,0,seconds),"A":summarize(&samples.samples,1,seconds),"B":summarize(&samples.samples,2,seconds),
        "device_bytes":null,"os_cache_hits":null,"errors":0,"timeouts":0});
    check_study(&row, p, study)?;
    if let Some(path) = log {
        let mut rows = warmup.rows;
        rows.extend(samples.rows);
        row["diagnosis"] = order::analyze(path, rows, name, slots, p.warm(), &row)?;
    }
    if let Ok(binding) = std::env::var("ANDAR_JOB") {
        row["job"] = json!(binding);
    }
    println!("{row}");
    Ok(())
}

pub fn bench(dir: &Path, p: Profile, seed: u64) -> io::Result<()> {
    let layout = Layout {
        generation: seed,
        half: p.half,
    };
    let env = environment::prepare(dir, layout.file_bytes() + (16 << 20))?;
    let failure = dir.join("failures.jsonl");
    fs::write(&failure, "")?;
    let input = json!({"mode":"buffered file","profile":p.name,"seed":seed,"format":1,
        "budget":p.slots*PAGE,"file_bytes":layout.file_bytes(),"payload_bytes":u64::from(p.half)*2*PAGE as u64,
        "os_cache":"uncontrolled after writing and verification","environment":env});
    fs::write(dir.join("run.json"), serde_json::to_string_pretty(&input)?)?;
    if let Err(e) = compare(dir, p, layout) {
        fs::write(
            failure,
            json!({"step":"file","error":e.to_string()}).to_string(),
        )?;
        return Err(e);
    }
    println!("Verified files and completed trials in {}", dir.display());
    Ok(())
}

pub fn prepare(args: &[String]) -> io::Result<()> {
    let [path, profile, seed, extra @ ..] = args else {
        return Err(Error::other("invalid preparation"));
    };
    let dir = Path::new(path);
    let p = Profile::parse(profile)?;
    let seed = seed.parse().map_err(Error::other)?;
    let layout = Layout {
        generation: seed,
        half: p.half,
    };
    let env = environment::prepare(dir, layout.file_bytes() + (16 << 20))?;
    let mut trace = create_source(dir, p, layout)?;
    // The coordinator independently rebuilds the exact snapshot before dispatch.
    if extra == ["--snapshot"] {
        return Ok(());
    }
    let mut names = vec!["lru", "clock", "scan-resistant", "direct"];
    match extra {
        [] => (),
        [workload] => {
            trace = study_input(dir, p, seed, workload, true)?;
            names.extend(["window-32", "resident-2q"]);
        }
        [workload, flag] if flag == "--protect" && p.name == "small" => {
            trace = study_input(dir, p, seed, workload, true)?;
            names = vec![
                "lru",
                "clock",
                "direct",
                "q2",
                "second-4096-8",
                "shield-4",
                "pace-8",
                "weigh-3",
            ];
        }
        [workload, flag] if flag == "--replica" && p.name == "small" => {
            trace = study_input(dir, p, seed, workload, true)?;
            names = vec!["lru", "clock", "direct", "q2", "second-4096-8"];
        }
        _ => return Err(Error::other("invalid preparation")),
    }
    let mut allocation = json!({});
    for name in names {
        for depth in DEPTHS {
            let engine = Engine::open(dir, layout, name, p.slots * PAGE)?;
            allocation[name] = json!(engine.allocation());
            execute(&engine, &trace, depth, Some(seed), None)?;
        }
    }
    let proof = json!({"profile":profile,"seed":seed,"environment":env,"allocation":allocation});
    fs::write(dir.join("run.json"), proof.to_string())?;
    println!("{proof}");
    Ok(())
}

/// Reuse one verified snapshot per generation. Timing still reads back
/// both exact inputs and runs in a separate process for each pair member.
pub fn preflight(args: &[String]) -> io::Result<()> {
    let [path, profile, seed, workload, depth, names @ ..] = args else {
        return Err(Error::other("expected preflight parameters"));
    };
    let dir = Path::new(path);
    let p = Profile::parse(profile)?;
    let seed = seed.parse().map_err(Error::other)?;
    let depth = depth.parse().map_err(Error::other)?;
    if !DEPTHS.contains(&depth) || names.is_empty() {
        return Err(Error::other("invalid preflight"));
    }
    let layout = Layout {
        generation: seed,
        half: p.half,
    };
    let trace = study_input(dir, p, seed, workload, true)?;
    let mut allocation = json!({});
    for name in names {
        let engine = Engine::open(dir, layout, name, p.slots * PAGE)?;
        allocation[name] = json!(engine.allocation());
        execute(&engine, &trace, depth, Some(seed), None)?;
    }
    println!("{allocation}");
    Ok(())
}

fn create_source(dir: &Path, p: Profile, layout: Layout) -> io::Result<Vec<Event>> {
    let seed = layout.generation;
    let path = dir.join("pages.andar");
    layout.create(&path, |key| Ok(payload(seed, key)))?;
    let source = Snapshot::open(&path, layout)?;
    for key in layout.keys() {
        validate(seed, key, &source.read(key)?)?;
    }
    let (trace, oracle) = workload::encode(p, seed, Case::Mixed);
    fs::write(dir.join("mixed.trace"), trace)?;
    fs::write(dir.join("mixed.oracle"), oracle)?;
    events(dir, p, seed)
}

fn compare(dir: &Path, p: Profile, layout: Layout) -> io::Result<()> {
    let seed = layout.generation;
    let trace = create_source(dir, p, layout)?;
    let mut results = fs::File::create_new(dir.join("results.jsonl"))?;
    let mut csv = fs::File::create_new(dir.join("summary.csv"))?;
    writeln!(csv, "{HEADER}")?;
    for depth in DEPTHS {
        for (index, name) in ORDER.into_iter().enumerate() {
            if index != 1 {
                let engine = Engine::open(dir, layout, name, p.slots * PAGE)?;
                execute(&engine, &trace, depth, Some(seed), None)?;
            }
            let output = Command::new(std::env::current_exe()?)
                .arg("__trial")
                .arg(dir)
                .args([p.name, &seed.to_string(), name, &depth.to_string()])
                .output()?;
            if !output.status.success() {
                return Err(Error::other(
                    String::from_utf8_lossy(&output.stderr).to_string(),
                ));
            }
            let mut row: Value = serde_json::from_slice(&output.stdout)?;
            let repeat = if index == 1 { 2 } else { 1 };
            row["repeat"] = json!(repeat);
            if row["A"]["requests"] != p.points
                || row["B"]["requests"] != p.half
                || row["B"]["file_reads"] != p.half
            {
                return Err(Error::other("file trial lost requests or scan reads"));
            }
            writeln!(results, "{row}")?;
            writeln!(csv, "{}", summary(&row))?;
        }
    }
    Ok(())
}

const ORDER: [&str; 5] = ["lru", "lru", "direct", "clock", "scan-resistant"];
const DEPTHS: [usize; 3] = [1, 4, 16];
const HEADER: &str = "depth,policy,repeat,requests,cache_hits,shared,file_reads,file_bytes,p50_ns,p95_ns,p99_ns,A_p99_ns,B_p99_ns,cpu_seconds,peak_rss_bytes,requests_per_second";

fn summary(row: &Value) -> String {
    let (depth, repeat, name) = (
        &row["depth"],
        &row["repeat"],
        row["policy"].as_str().unwrap_or_default(),
    );
    let all = &row["all"];
    format!(
        "{depth},{name},{repeat},{},{},{},{},{},{},{},{},{},{},{},{},{}",
        all["requests"],
        all["cache_hits"],
        all["shared"],
        all["file_reads"],
        all["file_bytes"],
        all["p50_ns"],
        all["p95_ns"],
        all["p99_ns"],
        row["A"]["p99_ns"],
        row["B"]["p99_ns"],
        row["cpu_seconds"],
        row["peak_rss_bytes"],
        all["requests_per_second"]
    )
}

fn saved(dir: &Path) -> io::Result<(Profile, Layout)> {
    let run: Value = serde_json::from_slice(&fs::read(dir.join("run.json"))?)?;
    if run["mode"] != "buffered file" || run["format"] != 1 {
        return Err(Error::other("expected a v1 file run"));
    }
    let p = Profile::parse(run["profile"].as_str().unwrap_or_default())?;
    let seed = run["seed"]
        .as_u64()
        .ok_or(Error::other("missing generation"))?;
    let layout = Layout {
        generation: seed,
        half: p.half,
    };

    if run != environment::saved(dir, layout.file_bytes() + (16 << 20))?
        || run.as_object().is_none_or(|r| r.len() != 9)
        || run["os_cache"] != "uncontrolled after writing and verification"
        || run["budget"] != p.slots * PAGE
        || run["file_bytes"] != layout.file_bytes()
        || run["payload_bytes"] != p.half as usize * 2 * PAGE
        || fs::metadata(dir.join("failures.jsonl"))?.len() != 0
    {
        return Err(Error::other(
            "invalid file run metadata or recorded failures",
        ));
    }
    Ok((p, layout))
}

fn check_counts(data: &Value, requests: u32, seconds: f64) -> io::Result<()> {
    let field = |name: &str| {
        data[name]
            .as_u64()
            .ok_or(Error::other("missing file counter"))
    };
    let reads = field("file_reads")?;
    let rate = data["requests_per_second"]
        .as_f64()
        .ok_or(Error::other("invalid throughput"))?;
    let expected = f64::from(requests) / seconds;
    if data.as_object().is_none_or(|v| v.len() != 9)
        || seconds <= 0.0
        || !expected.is_finite()
        || rate < 0.0
        || (rate - expected).abs() > 1e-12 * expected
        || field("p99_ns")? as f64 > seconds * 1e9 + 1.0
        || field("requests")? != u64::from(requests)
        || reads
            .checked_add(field("shared")?)
            .and_then(|n| n.checked_add(data["cache_hits"].as_u64()?))
            != Some(u64::from(requests))
        || field("file_bytes")? != reads * (PAGE + 8) as u64
        || field("p50_ns")? > field("p95_ns")?
        || field("p95_ns")? > field("p99_ns")?
    {
        return Err(Error::other("inconsistent file counters"));
    }
    Ok(())
}

pub(super) fn check_metrics(row: &Value, p: Profile) -> io::Result<()> {
    check_study(row, p, None)
}

fn check_study(row: &Value, p: Profile, study: Option<&str>) -> io::Result<()> {
    let count_b = if matches!(study, Some("alone" | "uniform")) {
        0
    } else {
        p.half
    };
    let seconds = row["seconds"]
        .as_f64()
        .ok_or(Error::other("invalid time"))?;
    let warm = row["warm_seconds"]
        .as_f64()
        .ok_or(Error::other("invalid warmup"))?;
    let scan_ok = if count_b == 0 {
        row["scan_seconds"].is_null()
    } else {
        row["scan_seconds"]
            .as_f64()
            .is_some_and(|n| n > 0.0 && n <= seconds)
    };
    if !scan_ok
        || !["device_bytes", "os_cache_hits"]
            .iter()
            .all(|k| row.get(k).is_some_and(Value::is_null))
        || !row
            .get("cpu_seconds")
            .is_some_and(|v| v.is_null() || v.as_f64().is_some_and(|n| n >= 0.0))
        || !row
            .get("peak_rss_bytes")
            .is_some_and(|v| v.is_null() || v.as_u64().is_some_and(|n| n > 0))
        || (!study.is_some_and(workload::study::may_reuse) && row["B"]["file_reads"] != count_b)
        || row["errors"] != 0
        || row["timeouts"] != 0
    {
        return Err(Error::other("invalid measurement or unsupported counter"));
    }
    for (part, count, time) in [
        ("warmup", p.warm(), warm),
        ("A", p.points, seconds),
        ("B", count_b, seconds),
        ("all", p.points + count_b, seconds),
    ] {
        check_counts(&row[part], count, time)?;
        if (row["policy"] == "direct" && row[part]["file_reads"] != count)
            || (row["depth"] == 1 && row[part]["shared"] != 0)
        {
            return Err(Error::other("impossible shared or cached read"));
        }
    }
    for field in ["cache_hits", "shared", "file_reads"] {
        let get = |part: &str| row[part][field].as_u64().unwrap();
        if get("A") + get("B") != get("all") {
            return Err(Error::other("inconsistent dataset totals"));
        }
    }
    Ok(())
}

pub fn verify(dir: &Path) -> io::Result<()> {
    let (p, layout) = saved(dir)?;
    let source = Snapshot::open(&dir.join("pages.andar"), layout)?;
    for key in layout.keys() {
        validate(layout.generation, key, &source.read(key)?)?;
    }
    let trace = events(dir, p, layout.generation)?;
    let data = fs::read_to_string(dir.join("results.jsonl"))?;
    let mut lines = data.lines();
    let mut csv = format!("{HEADER}\n");
    for depth in DEPTHS {
        for (index, name) in ORDER.into_iter().enumerate() {
            let line = lines.next().ok_or(Error::other("missing trial"))?;
            let row: Value = serde_json::from_str(line)?;
            if row.as_object().is_none_or(|r| r.len() != 19) || serde_json::to_string(&row)? != line
            {
                return Err(Error::other("invalid trial schema"));
            }
            let engine = Engine::open(dir, layout, name, p.slots * PAGE)?;
            let (bytes, slots) = engine.allocation();
            if row["depth"] != depth
                || row["policy"] != name
                || row["repeat"] != 1 + usize::from(index == 1)
                || row["cache_bytes"] != bytes
                || row["slots"] != slots
                || row["errors"] != 0
                || row["timeouts"] != 0
                || row["metadata_and_flights_bytes"] != bytes - slots * PAGE
                || row["B"]["file_reads"] != p.half
            {
                return Err(Error::other("invalid trial, budget or scan"));
            }
            check_metrics(&row, p)?;
            // Concurrent scheduling is variable. Only serial counters can be replayed exactly.
            if depth == 1 {
                let mut hits = 0;
                for e in &trace {
                    let (_, access) = engine.read(e.key)?;
                    if e.seq >= p.warm() && access == Access::Hit {
                        hits += 1;
                    }
                }
                if row["all"]["cache_hits"] != hits || row["all"]["shared"] != 0 {
                    return Err(Error::other("serial hit count differs from replay"));
                }
            }
            csv.push_str(&summary(&row));
            csv.push('\n');
        }
    }
    if lines.next().is_some() || fs::read_to_string(dir.join("summary.csv"))? != csv {
        return Err(Error::other("unexpected trial or inconsistent summary"));
    }
    println!("Verified every page, trial accounting and serial hit counts.");
    Ok(())
}
