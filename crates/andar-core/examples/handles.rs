//! One host, buffered reads. Keep every individual latency for offline analysis.
mod segment_fixture;
use andar_core::{
    PAGE,
    segments::{self, Phase},
    store,
};
use segment_fixture::*;
use std::{fs, io, path::Path, sync::Barrier, thread, time::Instant};

#[derive(Default)]
struct Sample {
    nanos: Vec<u64>,
    stages: [u64; 8],
    opens: usize,
    requests: usize,
}
enum Source {
    V1(store::Snapshot),
    Raw(segments::Snapshot),
}

struct Case {
    width: usize,
    depth: usize,
    hot: bool,
    seed: usize,
    contention: bool,
    schedule: Option<&'static str>,
}

impl Case {
    fn start(&self, i: usize) -> u32 {
        let span = if self.hot { 256 } else { HALF as usize };
        let base = (i % 2) * HALF as usize;
        let block = if i < 2 {
            127
        } else {
            (i / 2 * 7919 + self.seed) % (span - self.width + 1)
        };
        (base + block) as u32
    }

    fn pass(&self, source: &Source, profile: bool) -> io::Result<(Sample, u128)> {
        let n = self.width;
        let count = if self.schedule.is_some() {
            2048
        } else if n == 1 {
            512
        } else {
            256
        };
        let barrier = Barrier::new(self.depth);
        thread::scope(|scope| {
            let workers: Vec<_> = (0..self.depth)
                .map(|id| {
                    let barrier = &barrier;
                    scope.spawn(move || -> io::Result<_> {
                        let mut data = Sample {
                            nanos: Vec::with_capacity(count / self.depth),
                            ..Sample::default()
                        };
                        let mut returned = Vec::with_capacity(count / self.depth);
                        let (first, stride) = if self.schedule == Some("chunks") {
                            (id * (count / self.depth), 1)
                        } else {
                            (id, self.depth)
                        };
                        barrier.wait();
                        let begin = Instant::now();
                        for i in (first..count).step_by(stride).take(count / self.depth) {
                            let start = self.start(i);
                            let t = Instant::now();
                            let (bytes, calls) = match source {
                                Source::V1(v) => {
                                    let mut bytes = Vec::with_capacity(n * PAGE);
                                    for j in 0..n {
                                        bytes.extend_from_slice(&v.read(key(start + j as u32))?);
                                    }
                                    (bytes, n)
                                }
                                Source::Raw(s) => {
                                    let r = if profile {
                                        let mut clock = t;
                                        s.read_profiled(address(start), n, |phase| {
                                            let now = Instant::now();
                                            if !self.contention && phase == Phase::Lock {
                                                return;
                                            }
                                            data.stages[phase as usize] +=
                                                (now - clock).as_nanos() as u64;
                                            data.opens += usize::from(phase == Phase::Open);
                                            clock = now;
                                        })?
                                    } else {
                                        s.read(address(start), n)?
                                    };
                                    (r.bytes, r.requests)
                                }
                            };
                            data.nanos.push(t.elapsed().as_nanos() as u64);
                            data.requests += calls;
                            returned.push((start, bytes));
                        }
                        Ok((data, returned, begin, Instant::now()))
                    })
                })
                .collect();
            // Join everyone before verification so other readers see no oracle work.
            let parts = workers
                .into_iter()
                .map(|w| w.join().unwrap())
                .collect::<io::Result<Vec<_>>>()?;
            let first = parts.iter().map(|r| r.2).min().unwrap();
            let last = parts.iter().map(|r| r.3).max().unwrap();
            let mut all = Sample::default();
            for (p, returned, _, _) in parts {
                for (start, bytes) in returned {
                    assert_eq!(bytes.len(), n * PAGE);
                    for (j, chunk) in bytes.as_chunks::<PAGE>().0.iter().enumerate() {
                        assert_eq!(chunk, &page(start + j as u32), "wrong bytes");
                    }
                }
                all.requests += p.requests;
                all.opens += p.opens;
                all.nanos.extend(p.nanos);
                for (dst, v) in all.stages.iter_mut().zip(p.stages) {
                    *dst += v;
                }
            }
            Ok((all, (last - first).as_nanos()))
        })
    }

    fn trial(
        &self,
        dir: &Path,
        layout: store::Layout,
        label: &str,
        variant: &str,
    ) -> io::Result<()> {
        let source = match variant {
            "v1" => Source::V1(store::Snapshot::open(&dir.join("v1"), layout)?),
            v => {
                let s = segments::Snapshot::pin(dir, segments::current(dir)?)?;
                let v = v.trim_start_matches('t');
                Source::Raw(match v.split_once('-') {
                    Some((ways, count)) => {
                        s.with_shared_handles(count.parse().unwrap(), ways.parse().unwrap())?
                    }
                    None => s.with_handles(v.parse().unwrap())?,
                })
            }
        };
        let profile = variant.starts_with('t');
        self.pass(&source, profile)?;
        let (s, elapsed) = self.pass(&source, profile)?;
        let stages = &s.stages[..if self.contention { 8 } else { 7 }];
        println!(
            "{} {} {} {} {label} {variant} {elapsed} {} {} {:?} {:?}",
            self.depth,
            self.width,
            u8::from(self.hot),
            self.seed,
            s.requests,
            s.opens,
            stages,
            s.nanos
        );
        Ok(())
    }
}
fn main() -> io::Result<()> {
    let path = std::env::args_os().nth(1).expect("fresh directory");
    let mode = std::env::args_os().nth(2);
    let schedule = mode.as_deref() == Some(std::ffi::OsStr::new("--schedule"));
    let contention = match mode {
        None => false,
        Some(arg) if arg == "--contention" || schedule => true,
        _ => return Err(io::Error::other("expected --contention or --schedule")),
    };
    let dir = Path::new(&path);
    fs::create_dir(dir)?;
    let layout = store::Layout {
        generation: VERSION.generation,
        half: HALF,
    };
    layout.create(&dir.join("v1"), |k| {
        Ok(page((k.dataset - 1) * HALF + k.block))
    })?;
    let keys: Vec<_> = (0..HALF * 2).map(address).collect();
    segments::stage(dir, VERSION, 128, &keys, |k| {
        Ok(page((k.relation - 1) * HALF + k.block))
    })?;
    segments::publish(dir, VERSION, None)?;
    if schedule {
        for seed in 66..=71 {
            let order = match seed {
                66 => ["stripe", "stripe"],
                _ if seed % 2 == 1 => ["stripe", "chunks"],
                _ => ["chunks", "stripe"],
            };
            for label in order {
                Case {
                    width: 16,
                    depth: 16,
                    hot: true,
                    seed,
                    contention,
                    schedule: Some(label),
                }
                .trial(dir, layout, label, "2-64")?;
            }
        }
        return Ok(());
    }
    for width in [1, 16] {
        let src = vec![42u8; PAGE * width];
        let mut dst = vec![0; src.len()];
        let start = Instant::now();
        for _ in 0..1024 {
            std::hint::black_box(&mut dst).copy_from_slice(std::hint::black_box(&src));
        }
        println!("copy {width} {}", start.elapsed().as_nanos());
        assert_eq!(src, dst);
        for depth in [1, 4, 16] {
            for hot in [false, true] {
                let mut c = Case {
                    depth,
                    width,
                    hot,
                    seed: 42,
                    contention,
                    schedule: None,
                };
                if contention {
                    for cap in ["8", "64"] {
                        c.seed = 48;
                        for v in [cap, cap] {
                            c.trial(dir, layout, cap, v)?;
                        }
                        let one = format!("1-{cap}");
                        let two = format!("2-{cap}");
                        for v in [cap, &one, &two] {
                            c.trial(dir, layout, cap, &format!("t{v}"))?;
                        }
                        for seed in 49..=53 {
                            c.seed = seed;
                            for v in [one.as_str(), two.as_str()] {
                                let order = if seed % 2 == 1 { [cap, v] } else { [v, cap] };
                                for arm in order {
                                    c.trial(dir, layout, v, arm)?;
                                }
                            }
                        }
                    }
                    continue;
                }
                for v in ["0", "0", "t0", "t1", "t8", "t64"] {
                    c.trial(dir, layout, "cal", v)?;
                }
                for seed in 43..=47 {
                    c.seed = seed;
                    for v in ["1", "8", "64", "v1"] {
                        let order = if seed % 2 == 1 { ["0", v] } else { [v, "0"] };
                        for arm in order {
                            c.trial(dir, layout, v, arm)?;
                        }
                    }
                }
            }
        }
    }
    Ok(())
}
