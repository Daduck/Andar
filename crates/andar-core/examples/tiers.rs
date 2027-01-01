//! Serial file accounting. Output page counts, logical file length and reserved bytes.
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
fn page(key: Key) -> Page {
    let mut bytes = [key.block as u8; PAGE];
    bytes[..4].copy_from_slice(&key.dataset.to_le_bytes());
    bytes[4..8].copy_from_slice(&key.block.to_le_bytes());
    bytes
}

fn main() -> io::Result<()> {
    let args = std::env::args().skip(1).collect::<Vec<_>>();
    let [dir, size] = args.as_slice() else {
        panic!("expected a fresh directory and MiB")
    };
    let mib = match size.as_str() {
        "8" => 8,
        "128" => 128,
        _ => panic!("unsupported trial"),
    };
    let root = Path::new(dir);
    let budget = mib << 20;
    let disk = 2 * budget / PAGE;
    let groups = (budget - (1 << 20) - disk * 96) / (GROUP * (PAGE + 224));
    let hot = groups / 8;
    let half = (hot + groups * 5 / 2) * GROUP / 2;
    let layout = Layout {
        half: half as u32,
        generation: 42,
    };
    let file = root.join("snapshot");
    let scratch = root.join("cache");
    let deadline = Instant::now() + Duration::from_secs(900);
    fs::create_dir(root)?;
    layout.create(&file, |key| Ok(page(key)))?;
    assert!(layout.file_bytes() + (disk * PAGE) as u64 <= 2 << 30);
    let direct = Snapshot::open(&file, layout)?;
    println!("case,seed,arm,requests,source,hot,reads,writes,duplicates,length,allocation");
    for (name, factor, passes) in [
        ("once", 3, 1),
        ("ram", 1, 2),
        ("disk", 3, 2),
        ("over", 5, 2),
        ("reuse", 3, 3),
    ] {
        let scan = groups * factor / 2;
        for seed in 43..48 {
            for arm in ["direct", "ram", "tier"] {
                let slots = if arm == "tier" { disk } else { 0 };
                let reader = if arm == "direct" {
                    None
                } else {
                    Some(Tier::new(
                        Snapshot::open(&file, layout)?,
                        groups * GROUP,
                        (slots != 0).then_some((scratch.as_path(), slots)),
                        budget,
                    )?)
                };
                let mut hot_reads = 0;
                let mut requests = 0;
                for _ in 0..passes {
                    for i in 0..scan {
                        for g in [(i + seed) % hot, hot + (i + seed * 17) % scan] {
                            assert!(Instant::now() < deadline);
                            let before = reader.as_ref().map_or(requests, |r| r.attempts());
                            for j in 0..GROUP {
                                let n = g * GROUP + j;
                                let key = Key {
                                    dataset: 1 + (n / half) as u32,
                                    relation: 1,
                                    block: (n % half) as u32,
                                };
                                let got = match &reader {
                                    None => direct.read(key)?,
                                    Some(t) => t.read(key, deadline)?,
                                };
                                assert_eq!(got, page(key));
                                requests += 1;
                            }
                            if g < hot {
                                hot_reads +=
                                    reader.as_ref().map_or(requests, |r| r.attempts()) - before;
                            }
                        }
                    }
                }
                let (src, hits, writes, dups, alloc) = if let Some(r) = reader {
                    let s = r.stats();
                    assert_eq!(s.discarded, 0);
                    (
                        s.source_attempts,
                        s.disk_hits,
                        s.disk_writes,
                        s.duplicate_pages,
                        Tier::allocation(groups * GROUP, slots)?,
                    )
                } else {
                    (requests, 0, 0, 0, 0)
                };
                let length = if slots == 0 {
                    0
                } else {
                    let len = fs::metadata(&scratch)?.len();
                    assert!(len <= (disk * PAGE) as u64);
                    fs::remove_file(&scratch)?;
                    len
                };
                println!(
                    "{name},{seed},{arm},{requests},{src},{hot_reads},{hits},{writes},{dups},{length},{alloc}"
                );
            }
        }
    }
    assert!(Instant::now() < deadline);
    Ok(())
}
