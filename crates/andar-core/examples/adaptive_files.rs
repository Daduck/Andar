//! Buffered sharded fixture. File calls are not device accesses.
mod admission;
use admission::{Admission, RULES, Rule};
use andar_core::{
    Key, PAGE,
    store::{Layout, Page, Snapshot},
    tier::Tier,
};
use std::{
    fs, io,
    path::Path,
    time::{Duration, Instant},
};

const GROUP: usize = 64;
const MIB: usize = 1 << 20;
const DISK: usize = 160 * MIB / PAGE;
const BUDGET: usize = 126 * MIB;

fn page(generation: u64, key: Key) -> Page {
    let mut page = [key.block as u8; PAGE];
    page[..8].copy_from_slice(&generation.to_le_bytes());
    page[8..12].copy_from_slice(&key.dataset.to_le_bytes());
    page[12..16].copy_from_slice(&key.block.to_le_bytes());
    page
}

fn layout(i: usize) -> Layout {
    Layout {
        generation: 60000 + i as u64,
        half: (160 * MIB / PAGE) as u32,
    }
}

struct Shard {
    reader: Tier,
    controller: Admission,
    hot: u64,
}

fn main() -> io::Result<()> {
    let deadline = Instant::now() + Duration::from_secs(900);
    let args: Vec<_> = std::env::args().skip(1).collect();
    let [directory, size] = args.as_slice() else {
        panic!("fresh path and nominal MiB")
    };
    let root = Path::new(directory);
    let mib = size.parse::<usize>().unwrap();
    assert!(matches!(mib, 512 | 1024 | 2048 | 4096 | 8192));
    let count = mib / 128;
    assert!(count * 770 <= 50 * 1024);
    let mut ram = GROUP;
    while Tier::allocation(ram + GROUP, DISK)? <= BUDGET {
        ram += GROUP;
    }
    let allocation = Tier::allocation(ram, DISK)?;
    assert!((145..256).contains(&(ram / GROUP)));
    fs::create_dir(root)?;
    let source = |i: usize| root.join(format!("snapshot-{i}"));
    let copy = |i: usize| root.join(format!("copy-{i}"));
    for i in 0..count {
        let l = layout(i);
        assert!(Instant::now() < deadline && l.file_bytes() < 321 * MIB as u64);
        l.create(&source(i), |key| Ok(page(l.generation, key)))?;
    }
    println!(
        "mib,rule,shard,ram,allocation,source_bytes,requests,source,hot,reads,writes,copies,length"
    );
    for rule in RULES {
        let mut shards = Vec::new();
        for i in 0..count {
            let snapshot = Snapshot::open(&source(i), layout(i))?;
            shards.push(Shard {
                reader: Tier::new(snapshot, ram, Some((&copy(i), DISK)), BUDGET)?,
                controller: Admission::new(rule, ram / GROUP, 1),
                hot: 0,
            });
        }
        let limit = if rule == Rule::Bypass { 32 } else { 288 };
        for j in 0..512 {
            for scan in [false, true] {
                for (i, s) in shards.iter_mut().enumerate() {
                    let g = if scan {
                        32 + (j + 60 * 17 + i) % 256
                    } else {
                        (j + 60 + i) % 32
                    };
                    let key = Key {
                        dataset: 1,
                        relation: 1,
                        block: g as u32,
                    };
                    let admit = s.controller.observe(key, scan);
                    let before = s.reader.attempts();
                    for k in 0..GROUP {
                        let key = Key {
                            block: (g * GROUP + k) as u32,
                            ..key
                        };
                        let bytes = s.reader.read_with_admission(key, deadline, admit)?;
                        assert_eq!(bytes, page(layout(i).generation, key));
                    }
                    if !scan {
                        s.hot += s.reader.attempts() - before;
                    }
                    // No source hit admitted after all distinct offers were stored.
                    assert!(s.reader.attempts() <= 512 * GROUP as u64 + 32 * GROUP as u64);
                    assert!(fs::metadata(copy(i))?.len() <= (limit * GROUP * PAGE) as u64);
                }
            }
        }
        for (i, s) in shards.into_iter().enumerate() {
            let v = s.reader.stats();
            assert_eq!(v.discarded, 0);
            assert_eq!(v.disk_writes, (limit * GROUP) as u64);
            let len = fs::metadata(copy(i))?.len();
            assert_eq!(len, v.disk_writes * PAGE as u64);
            println!(
                "{mib},{rule:?},{i},{ram},{allocation},{},{},{},{},{},{},{},{len}",
                layout(i).file_bytes(),
                1024 * GROUP,
                v.source_attempts,
                s.hot,
                v.disk_hits,
                v.disk_writes,
                v.duplicate_pages
            );
            drop(s);
            fs::remove_file(copy(i))?;
        }
    }
    for i in 0..count {
        fs::remove_file(source(i))?;
    }
    fs::remove_dir(root)?;
    Ok(())
}
