//! Serial control for fixed-size compressed admission. No flights or lock overhead.
use super::{events, metrics, validate};
use andar_bench::workload::{Event, Profile};
use andar_core::{
    PAGE,
    cache::{Cache, Policy},
    store::{Layout, Page, Snapshot},
};
use lz4_flex::block::{self, CompressTable};
use serde_json::{Value, json};
use std::{
    fs,
    io::{self, Error},
    path::Path,
    time::{Duration, Instant},
};

const HALF: usize = PAGE / 2;
const SCRATCH: usize = block::get_maximum_output_size(PAGE);
struct Encoder {
    table: CompressTable,
    output: [u8; SCRATCH],
}
struct Entry<const N: usize> {
    data: [u8; N],
    length: usize,
}

#[derive(Default)]
struct Stats {
    reads: u64,
    overflows: u64,
    encode: Duration,
    decode: Duration,
}

fn pass<const N: usize>(
    source: &Snapshot,
    layout: Layout,
    profile: Profile,
    trace: &[Event],
    check: bool,
) -> io::Result<Value> {
    let budget = profile.slots * PAGE;
    let packed = N == HALF;
    let scratch = if packed { size_of::<Encoder>() } else { 0 };
    let slots = (budget - scratch - size_of::<Cache<Entry<N>>>()) / Cache::<Entry<N>>::PER_SLOT;
    let mut cache = Cache::<Entry<N>>::new(Policy::ScanResistant, slots);
    let allocation = cache.allocated_bytes() + scratch;
    if allocation > budget {
        return Err(Error::other("codec exceeded budget"));
    }
    let mut encoder = packed.then(|| {
        Box::new(Encoder {
            table: CompressTable::default(),
            output: [0; SCRATCH],
        })
    });
    let mut stats = Stats::default();
    let mut before = None;
    let mut start = Instant::now();
    for event in trace {
        if event.seq == profile.warm() {
            stats = Stats::default();
            if !check {
                before = metrics().0;
            }
            start = Instant::now();
        }
        let (hit, admit) = cache.lookup(event.key);
        let mut page: Page = [0; PAGE];
        if let Some(entry) = hit {
            if packed {
                let begin = Instant::now();
                let decoded = block::decompress_into(&entry.data[..entry.length], &mut page)
                    .map_err(|_| Error::other("LZ4 decode failed"))?;
                if decoded != PAGE {
                    return Err(Error::other("short LZ4 page"));
                }
                stats.decode += begin.elapsed();
            } else {
                page.copy_from_slice(&entry.data);
            }
        } else {
            page = source.read(event.key)?;
            stats.reads += 1;
            if admit {
                let bytes = if let Some(enc) = encoder.as_mut() {
                    let begin = Instant::now();
                    let n = block::compress_into_with_table(&page, &mut enc.output, &mut enc.table)
                        .map_err(|_| Error::other("LZ4 encode failed"))?;
                    stats.encode += begin.elapsed();
                    &enc.output[..n]
                } else {
                    &page[..]
                };
                if bytes.len() <= N {
                    let mut entry = Entry {
                        data: [0; N],
                        length: bytes.len(),
                    };
                    entry.data[..entry.length].copy_from_slice(bytes);
                    cache.fill(event.key, entry, true);
                } else {
                    stats.overflows += 1;
                }
            }
        }
        if check {
            validate(layout.generation, event.key, &page)?;
        }
        std::hint::black_box(&page);
    }
    let elapsed = start.elapsed().as_secs_f64();
    let count = profile.points + profile.half;
    let cpu = before.and_then(|a| metrics().0.map(|b| (b - a) * 1e9 / f64::from(count)));
    Ok(
        json!({"codec":if packed{"lz4"}else{"raw"},"requests":count,"budget_bytes":budget,"allocated_bytes":allocation,
        "slots":slots,"resident":cache.keys().count(),"slot_bytes":N,"metadata_bytes":allocation-scratch-slots*N,
        "scratch_bytes":scratch,"file_reads":stats.reads,"file_bytes":stats.reads*(PAGE+8) as u64,
        "overflow_bypasses":stats.overflows,"cpu_ns_per_request":cpu,"seconds":elapsed,
        "encode_seconds":stats.encode.as_secs_f64(),"decode_seconds":stats.decode.as_secs_f64()}),
    )
}

pub fn compare(dir: &Path) -> io::Result<()> {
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
    let source = Snapshot::open(&dir.join("pages.andar"), layout)?;
    let trace = events(dir, p, seed)?;
    for check in [true, false] {
        let raw = pass::<PAGE>(&source, layout, p, &trace, check)?;
        let compressed = pass::<HALF>(&source, layout, p, &trace, check)?;
        if !check {
            println!("{raw}\n{compressed}");
        }
    }
    Ok(())
}
