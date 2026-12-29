//! Offline byte oracle for a disposable 7a export. There is no live cluster path.
#![forbid(unsafe_code)]
use andar_core::{
    Key, PAGE,
    cache::Policy,
    reader::{Access, Reader},
    store::{Layout, Page, Snapshot},
};
use std::{
    fs,
    io::{self, Error, Read},
    path::Path,
};

fn compare(snapshot: &Snapshot, key: Key, expected: &Page) -> io::Result<()> {
    if snapshot.read(key)? != *expected {
        return Err(Error::other("page mismatch"));
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let args: Vec<_> = std::env::args().collect();
    if args.len() != 5 || !matches!(args[1].as_str(), "pack" | "verify" | "cache1" | "cache4") {
        return Err(Error::other(
            "expected pack|verify|cache1|cache4 generation pages observed",
        ));
    }
    let generation: u64 = args[2].parse().map_err(|_| Error::other("generation"))?;
    let pages: u32 = args[3].parse().map_err(|_| Error::other("pages"))?;
    let observed: usize = args[4].parse().map_err(|_| Error::other("observed"))?;
    if !(1..=8192).contains(&pages)
        || fs::metadata("pages.bin")?.len() != u64::from(pages) * PAGE as u64
    {
        return Err(Error::other("page count"));
    }
    let layout = Layout {
        generation,
        half: pages.div_ceil(2),
    };
    let target = Path::new("frozen.v1");
    let mut source = io::BufReader::new(fs::File::open("pages.bin")?);
    if args[1] == "pack" {
        let mut count = 0;
        layout.create(target, |_| {
            let mut page = [0; PAGE];
            if count < pages {
                source.read_exact(&mut page)?;
            }
            count += 1;
            Ok(page)
        })?;
    }
    let snapshot = Snapshot::open(target, layout)?;
    let raw = fs::read("pages.bin")?;
    let keys: Vec<_> = layout.keys().collect();
    let check = |i: usize| {
        let page: &Page = if i < pages as usize {
            raw[i * PAGE..(i + 1) * PAGE].try_into().unwrap()
        } else {
            &[0; PAGE]
        };
        compare(&snapshot, keys[i], page)
    };
    for i in 0..keys.len() {
        check(i)?;
    }
    let trace = fs::read_to_string("observed.txt")?;
    if trace.lines().count() != observed {
        return Err(Error::other("observation count"));
    }
    let mut indices = Vec::new();
    for line in trace.lines() {
        let i: usize = line.parse().map_err(|_| Error::other("invalid index"))?;
        if i >= pages as usize {
            return Err(Error::other("outside export"));
        }
        check(i)?;
        indices.push(i);
    }
    if matches!(args[1].as_str(), "cache1" | "cache4") {
        let budget = if args[1] == "cache1" {
            1 << 20
        } else {
            4 << 20
        };
        let reader = Reader::new(snapshot, Policy::Lru, budget)?;
        let (bytes, slots) = reader.allocation();
        if bytes > budget || Reader::capacity(budget)? != (bytes, slots) {
            return Err(Error::other("cache accounting"));
        }
        let mut history = String::new();
        for i in indices {
            let (page, access) = reader.read(keys[i])?;
            if page != raw[i * PAGE..(i + 1) * PAGE] {
                return Err(Error::other("cached bytes differ"));
            }
            history.push(match access {
                Access::Hit => 'H',
                Access::Source => 'M',
                Access::Shared => return Err(Error::other("unexpected follower")),
            });
        }
        println!("{bytes} {slots} {history}");
        return Ok(());
    }
    println!("{generation} {pages} {observed}");
    Ok(())
}
