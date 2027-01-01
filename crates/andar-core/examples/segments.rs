//! Serial buffered accounting only. No timing verdict.
use andar_core::{
    Key, PAGE,
    segments::{self, Address, Version},
    store::{self, Layout, Page},
};
use std::{
    fs,
    io::{self, Error},
    path::Path,
    time::Instant,
};

const HALF: u32 = 4112;
const VERSION: Version = Version {
    cluster: 17,
    generation: 42,
};
fn address(i: u32) -> Address {
    Address {
        tablespace: 1663,
        database: 5,
        relation: 1 + i / HALF,
        fork: 0,
        block: i % HALF,
    }
}
fn key(i: u32) -> Key {
    Key {
        dataset: 1 + i / HALF,
        relation: 1,
        block: i % HALF,
    }
}
fn page(i: u32) -> Page {
    let mut data = [0; PAGE];
    for (j, chunk) in data.as_chunks_mut::<8>().0.iter_mut().enumerate() {
        let n = (u64::from(i) << 32) | j as u64;
        *chunk = n.wrapping_mul(0x9e3779b97f4a7c15).to_le_bytes();
    }
    data
}

fn replay(mut read: impl FnMut(u32, usize) -> io::Result<segments::Range>) -> io::Result<()> {
    for (length, count) in [(1usize, 512u32), (16, 256)] {
        let mut elapsed = Vec::new();
        let (mut calls, mut cold) = (0, 0);
        for n in 0..count {
            let relation = (n % 2) * HALF;
            let block = match n / 2 {
                0 => 0,
                1 => HALF - length as u32,
                2 => 31,
                3 => 127,
                4 => 511,
                5 => 2047,
                6 => 4079,
                i => (i * 7919 + 42) % (HALF - length as u32 + 1),
            };
            let start = relation + block;
            let t = Instant::now();
            let result = read(start, length)?;
            elapsed.push(t.elapsed().as_nanos());
            calls += result.requests;
            cold += result.whole_segment_bytes;
            if result.bytes.len() != length * PAGE {
                return Err(Error::other("short range"));
            }
            for (j, actual) in result.bytes.as_chunks::<PAGE>().0.iter().enumerate() {
                if actual != &page(start + j as u32) {
                    return Err(Error::other("page mismatch"));
                }
            }
        }
        elapsed.sort_unstable();
        println!(
            "reads {length} {count} {calls} {cold} {} {}",
            elapsed[elapsed.len() / 2],
            elapsed[elapsed.len() * 99 / 100]
        );
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let mut args = std::env::args().skip(1);
    let path = args
        .next()
        .ok_or_else(|| Error::other("new directory required"))?;
    let root = Path::new(&path);
    let capacity: usize = args
        .next()
        .and_then(|v| v.parse().ok())
        .ok_or_else(|| Error::other("capacity in pages, 0 for v1"))?;
    fs::create_dir(root)?;
    if capacity == 0 {
        let layout = Layout {
            generation: VERSION.generation,
            half: HALF,
        };
        let path = root.join("snapshot");
        layout.create(&path, |k| Ok(page((k.dataset - 1) * HALF + k.block)))?;
        let source = store::Snapshot::open(&path, layout)?;
        return replay(|start, n| {
            let mut bytes = Vec::with_capacity(n * PAGE);
            for j in 0..n {
                bytes.extend_from_slice(&source.read(key(start + j as u32))?);
            }
            Ok(segments::Range {
                bytes,
                requests: n,
                whole_segment_bytes: n * (PAGE + 8),
            })
        });
    }
    let keys: Vec<_> = (0..HALF * 2).map(address).collect();
    segments::stage(root, VERSION, capacity, &keys, |k| {
        Ok(page((k.relation - 1) * HALF + k.block))
    })?;
    segments::publish(root, VERSION, None)?;
    let source = segments::Snapshot::pin(root, segments::current(root)?)?;
    replay(|start, n| source.read(address(start), n))
}
