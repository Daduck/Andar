//! Private differential oracle. Keep the production cache and its layout unchanged.
use andar_bench::workload::{self, Profile, study};
use andar_core::{
    Key, PAGE,
    cache::{Cache, Policy},
    reader::Reader,
};
use std::cell::Cell;
use std::collections::HashMap;
use std::fs::{self, File};
use std::io::{self, Error, Read, Write};
use std::path::Path;

// A displaced value is dropped synchronously by Cache::fill. Observe the actual
// victim instead of duplicating the replacement algorithm in the harness.
struct Entry<'a> {
    key: Key,
    evicted: &'a Cell<Option<Key>>,
}

impl Drop for Entry<'_> {
    fn drop(&mut self) {
        self.evicted.set(Some(self.key));
    }
}

fn field(data: &[u8], offset: usize) -> u32 {
    u32::from_le_bytes(data[offset..offset + 4].try_into().unwrap())
}

fn decode(data: &[u8], answers: &[u8], slots: usize) -> io::Result<Vec<Key>> {
    if data.len() < 60
        || &data[..8] != b"ANDTRC02"
        || field(data, 8) != 2
        || field(data, 12) != 1
        || field(data, 16) != PAGE as u32
        || field(data, 20) != 65536
        || field(data, 24) != 2048
        || field(data, 28) != 100000
        || field(data, 32) as usize >= study::NAMES.len()
        || !(data.len() - 44).is_multiple_of(16)
        || answers.len() * 2 != data.len() - 44
        || !(1..=4096).contains(&slots)
    {
        return Err(Error::other("invalid trace"));
    }
    let mut keys = Vec::new();
    for (i, row) in data[44..].as_chunks::<16>().0.iter().enumerate() {
        let key = Key {
            dataset: field(row, 4),
            relation: field(row, 8),
            block: field(row, 12),
        };
        if field(row, 0) as usize != i
            || !(1..=2).contains(&key.dataset)
            || key.relation != 1
            || key.block >= 32768
            || answers[8 * i..8 * i + 8] != workload::identity(key).to_le_bytes()
        {
            return Err(Error::other("invalid request"));
        }
        keys.push(key);
    }
    Ok(keys)
}

fn replay(data: &[u8], answers: &[u8], policy: Policy, slots: usize) -> io::Result<Vec<u8>> {
    let evicted = Cell::new(None);
    let mut cache: Cache<Entry<'_>> = Cache::new(policy, slots);
    let mut out = Vec::new();
    for key in decode(data, answers, slots)? {
        let (hit, admit) = cache.lookup(key);
        let code = if let Some(value) = hit {
            assert_eq!(value.key, key);
            1
        } else if admit {
            assert!(cache.fill(
                key,
                Entry {
                    key,
                    evicted: &evicted
                },
                true
            ));
            evicted
                .take()
                .map_or(2, |k| 3 + (k.dataset - 1) * 32768 + k.block)
        } else {
            0
        };
        out.extend(code.to_le_bytes());
    }
    Ok(out)
}

// Input records in original trace order: lookup tick, publication or copy tick
// (zero for hits), code. Ticks are captured inside the Blood mutex.
fn observed(policy: Policy, slots: usize) -> io::Result<()> {
    let keys = decode(&fs::read("input.trace")?, &fs::read("input.oracle")?, slots)?;
    let mut input = Vec::new();
    io::stdin()
        .take((keys.len() * 12 + 1) as u64)
        .read_to_end(&mut input)?;
    if input.len() != keys.len() * 12 {
        return Err(Error::other("order length"));
    }
    let mut events = Vec::new();
    for (i, row) in input.as_chunks::<12>().0.iter().enumerate() {
        let (lookup, publish, code) = (field(row, 0), field(row, 4), field(row, 8));
        if (publish == 0) != (code == 1) || (publish != 0 && publish <= lookup) {
            return Err(Error::other("invalid publication"));
        }
        events.push((lookup, i, false, code));
        if publish != 0 {
            events.push((publish, i, true, code));
        }
    }
    events.sort_unstable();
    let evicted = Cell::new(None);
    let mut cache: Cache<Entry<'_>> = Cache::new(policy, slots);
    let mut active = HashMap::new();
    let mut waiting: HashMap<Key, usize> = HashMap::new();
    for (j, (tick, i, publication, code)) in events.into_iter().enumerate() {
        if tick as usize != j + 1 {
            return Err(Error::other("order gap"));
        }
        let key = keys[i];
        if publication {
            if code == 65539 {
                let followers = waiting
                    .get_mut(&key)
                    .ok_or(Error::other("unknown follower"))?;
                if active.contains_key(&key) || *followers == 0 {
                    return Err(Error::other("unpublished page"));
                }
                *followers -= 1;
                if *followers == 0 {
                    waiting.remove(&key);
                }
                continue;
            }
            let (leader, admit) = active.remove(&key).ok_or(Error::other("unknown leader"))?;
            if leader != i {
                return Err(Error::other("wrong leader"));
            }
            if waiting.get(&key) == Some(&0) {
                waiting.remove(&key);
            }
            let expected = if admit {
                if !cache.fill(
                    key,
                    Entry {
                        key,
                        evicted: &evicted,
                    },
                    true,
                ) {
                    return Err(Error::other("duplicate fill"));
                }
                evicted
                    .take()
                    .map_or(2, |k| 3 + (k.dataset - 1) * 32768 + k.block)
            } else {
                0
            };
            if expected != code {
                return Err(Error::other("wrong admission or victim"));
            }
        } else {
            let (hit, admit) = cache.lookup(key);
            if hit.is_some() != (code == 1) {
                return Err(Error::other("wrong hit"));
            }
            if code == 65539 {
                // A follower can copy a published page until the last waiter leaves.
                *waiting
                    .get_mut(&key)
                    .ok_or(Error::other("orphan follower"))? += 1;
            } else if code != 1
                && (waiting.insert(key, 0).is_some()
                    || active.insert(key, (i, admit)).is_some()
                    || waiting.len() > 16)
            {
                return Err(Error::other("invalid flight"));
            }
        }
    }
    if !active.is_empty() || !waiting.is_empty() {
        return Err(Error::other("unfinished"));
    }
    Ok(())
}

fn main() -> io::Result<()> {
    let args: Vec<_> = std::env::args().skip(1).collect();
    match args.as_slice() {
        [cmd, root, workload, seed] if cmd == "generate" => {
            let (trace, answers) = study::encode(
                Profile::SMALL,
                seed.parse().map_err(Error::other)?,
                workload,
            )?;
            let dir = Path::new(root);
            fs::create_dir(dir)?;
            File::create_new(dir.join("input.trace"))?.write_all(&trace)?;
            File::create_new(dir.join("input.oracle"))?.write_all(&answers)
        }
        [cmd, name, mib] if cmd == "capacity" => {
            let policy = Policy::named(name).ok_or(Error::other("policy"))?;
            let budget = mib.parse::<usize>().map_err(Error::other)?;
            if !matches!(budget, 16 | 24 | 32) {
                return Err(Error::other("budget"));
            }
            let (bytes, slots) = Reader::capacity_for(policy, budget << 20)?;
            println!("{bytes} {slots}");
            Ok(())
        }
        [cmd, name, count] if cmd == "observed" => observed(
            Policy::named(name).ok_or(Error::other("policy"))?,
            count.parse().map_err(Error::other)?,
        ),
        [cmd, name, count] if cmd == "replay" => {
            let policy = Policy::named(name).ok_or(Error::other("policy"))?;
            let data = fs::read("input.trace")?;
            let answers = fs::read("input.oracle")?;
            io::stdout().write_all(&replay(
                &data,
                &answers,
                policy,
                count.parse().map_err(Error::other)?,
            )?)
        }
        _ => Err(Error::other(
            "expected generate DIR WORKLOAD SEED, capacity POLICY MIB or replay POLICY SLOTS",
        )),
    }
}
