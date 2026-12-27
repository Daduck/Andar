//! Serial, immediate fills. No device or concurrent timing inference.
use andar_bench::workload::{self, Event, Profile, study};
use andar_core::{
    PAGE,
    cache::{Cache, Policy},
    reader::Reader,
};
use serde_json::{Value, json};
use std::{
    collections::HashSet,
    fs,
    io::{self, Error},
};

fn simulate(
    events: &[Event],
    warm: usize,
    budget: usize,
    policy: Option<Policy>,
) -> io::Result<Value> {
    detailed(events, warm, budget, policy, false)
}

fn detailed(
    events: &[Event],
    warm: usize,
    budget: usize,
    policy: Option<Policy>,
    diagnostics: bool,
) -> io::Result<Value> {
    let (bytes, slots) = if let Some(p) = policy {
        Reader::capacity_for(p, budget)?
    } else {
        (0, 0)
    };
    let mut cache = policy.map(|p| Cache::new(p, slots));
    let mut seen = HashSet::new();
    let mut hits = [0usize; 2];
    let mut reads = hits;
    let mut fills = hits;
    let mut evictions = 0usize;
    let mut warm_returns = 0;
    let (mut admissions, mut resets, mut rereads) = (0, 0, 0);
    for (i, e) in events.iter().enumerate() {
        let key = e.key;
        let db = key.dataset as usize - 1;
        let measured = i >= warm;
        let mut hit = false;
        if let Some(c) = &mut cache {
            if i == warm {
                warm_returns = c.history_returns();
            }
            let (value, admit, reset) = c.lookup_detail(key);
            if let Some(v) = value {
                if *v != e.expected {
                    return Err(Error::other("wrong cached identity"));
                }
                hit = true;
            } else {
                let full = c.full();
                let filled = c.fill(key, workload::identity(key), admit);
                if measured && filled {
                    fills[db] += 1;
                    evictions += usize::from(full);
                }
                if db == 1 && measured && filled {
                    admissions += 1;
                }
            }
            if db == 1 && measured && reset {
                resets += 1;
            }
        }
        let repeated = !seen.insert(key);
        if measured {
            if hit {
                hits[db] += 1;
            } else {
                reads[db] += 1;
                rereads += usize::from(repeated);
            }
        }
    }
    let mut row = json!({"policy":policy.map_or("direct", Policy::name),"cache_bytes":bytes,"slots":slots,
        "metadata_and_flights_bytes":bytes-slots*PAGE,"a_hits":hits[0],"b_hits":hits[1],
        "a_misses":reads[0],"b_misses":reads[1],"rereads":rereads,
        "scan_admissions":admissions,"scan_resets":resets,
        "source_bytes":(reads[0]+reads[1])*PAGE});
    if diagnostics {
        row["a_admissions"] = json!(fills[0]);
        row["a_bypass"] = json!(reads[0] - fills[0]);
        row["b_bypass"] = json!(reads[1] - fills[1]);
        row["evictions"] = json!(evictions);
        row["history_returns"] =
            json!(cache.as_ref().map_or(0, Cache::history_returns) - warm_returns);
        row["history_bytes"] = json!(policy.map_or(0, Policy::history_bytes));
    }
    Ok(row)
}

/// Selection only has access to development schedules. File preflights
/// request a single serial prediction after a policy has been frozen.
pub fn reuse(args: &[String]) -> io::Result<()> {
    let [name, seed, stage, extra @ ..] = args else {
        return Err(Error::other("expected policy seed stage [workload]"));
    };
    let seed: u64 = seed.parse().map_err(Error::other)?;
    let policy = if name == "direct" {
        None
    } else {
        Some(Policy::named(name).ok_or(Error::other("unknown policy"))?)
    };
    let p = Profile::SMALL;
    let warm = p.warm() as usize;
    let mut out = json!({});
    let names = match (stage.as_str(), extra) {
        ("file", [one]) => vec![one.as_str()],
        ("transition", []) if matches!(seed, 710061 | 810101 | 810103 | 810107) => {
            let mut names = vec![
                "mixed",
                "repeat",
                "alternate",
                "alone",
                "uniform",
                "shift-during",
                "shift-after",
                "overlap",
                "partial",
                "below",
                "at",
                "above",
                "range-2047",
                "range-2049",
                "range-2176",
            ];
            names.extend_from_slice(&study::NAMES[29..36]);
            names
        }
        ("full" | "quick" | "extend", []) if [42, 211, 223, 227].contains(&seed) => {
            let mut names = study::NAMES[..28].to_vec();
            names.push("reverse-16");
            names
        }
        _ => return Err(Error::other("invalid screen")),
    };
    for name in names {
        for kib in [16384, 24576, 32768] {
            let quick =
                kib != 24576 && matches!(name, "mixed" | "repeat" | "alternate" | "shift-during");
            if (stage == "quick" && !quick)
                || (stage == "extend" && quick)
                || (stage == "file" && kib != 32768)
            {
                continue;
            }
            let (_, slots) = Reader::capacity(kib * 1024)?;
            let reverse = name == "reverse-16" && stage != "file";
            let mut events =
                study::trace_for(p, seed, if reverse { "mixed" } else { name }, slots)?;
            if reverse {
                let (a, b) = events.split_at_mut(warm);
                for group in a.chunks_mut(16).chain(b.chunks_mut(16)) {
                    group.reverse();
                }
            }
            let mut row = detailed(&events, warm, kib * 1024, policy, true)?;
            row["range_pages"] = json!(study::range_pages(p, name, slots));
            row["reference_slots"] = json!(slots);
            out[format!("{name}/{kib}")] = row;
        }
    }
    println!("{out}");
    Ok(())
}

/// Version 1 of the local search. Reserved schedules never enter selection.
pub fn screen(p: Profile, name: &str) -> io::Result<()> {
    let policy = if name == "direct" {
        None
    } else {
        Some(Policy::named(name).ok_or(Error::other("unknown setting"))?)
    };
    let warm = p.warm() as usize;
    let mut results = json!({});
    for &workload in &study::NAMES[..12] {
        let mut events = study::trace(p, 42, workload)?;
        for order in [workload, "reverse-16"] {
            if order == "reverse-16" {
                if workload != "mixed" {
                    break;
                }
                let (a, b) = events.split_at_mut(warm);
                for chunk in a.chunks_mut(16).chain(b.chunks_mut(16)) {
                    chunk.reverse();
                }
            }
            for kib in [p.slots * 4, p.slots * 8] {
                results[format!("{order}/{kib}")] = simulate(&events, warm, kib * 1024, policy)?;
            }
        }
    }
    println!("{results}");
    Ok(())
}

fn orders(text: &str, events: &[Event], warm: usize) -> io::Result<[Vec<Event>; 2]> {
    let bad = || Error::other("invalid observation input");
    let mut rows = text.lines();
    if !rows
        .next()
        .is_some_and(|line| line.starts_with("seq,dataset,relation,block,dispatch,lookup,"))
    {
        return Err(bad());
    }
    let mut keys = Vec::new();
    let mut ticks = HashSet::new();
    for e in events {
        let mut fields = rows.next().ok_or_else(bad)?.split(',');
        let mut next = || {
            fields
                .next()
                .ok_or_else(bad)?
                .parse::<u64>()
                .map_err(Error::other)
        };
        for n in [e.seq, e.key.dataset, e.key.relation, e.key.block] {
            if next()? != u64::from(n) {
                return Err(bad());
            }
        }
        let pair = [next()?, next()?];
        if pair[0] >= pair[1] || !pair.iter().all(|t| ticks.insert(*t)) {
            return Err(bad());
        }
        keys.push((pair, *e));
    }
    if rows.next().is_some() {
        return Err(bad());
    }
    let mut out = [Vec::new(), Vec::new()];
    for (i, dest) in out.iter_mut().enumerate() {
        keys.sort_unstable_by_key(|r| r.0[i]);
        for (_, e) in &keys {
            if (dest.len() < warm) != (e.seq < (warm as u32)) {
                return Err(bad());
            }
            dest.push(*e);
        }
    }
    Ok(out)
}

pub fn run(args: &[String]) -> io::Result<()> {
    let [profile, seed, name, kib, extra @ ..] = args else {
        return Err(Error::other(
            "expected profile seed workload KiB [order.csv]",
        ));
    };
    let p = Profile::parse(profile)?;
    let seed = seed.parse().map_err(Error::other)?;
    let kib: usize = kib.parse().map_err(Error::other)?;
    if ![p.slots * 4, p.slots * 8].contains(&kib) {
        return Err(Error::other("unsupported budget"));
    }
    let input = study::trace(p, seed, name)?;
    let warm = p.warm() as usize;
    let mut replay = vec![("original", input)];
    match extra {
        [] => (),
        [path] if name == "mixed" => {
            let [dispatch, lookup] = orders(&fs::read_to_string(path)?, &replay[0].1, warm)?;
            replay.extend([("dispatch", dispatch), ("lookup", lookup)]);
        }
        _ => return Err(Error::other("invalid order arguments")),
    }
    let mut results = json!({});
    for (order, events) in replay {
        let mut rows = Vec::new();
        for policy in Policy::STUDY.into_iter().map(Some).chain([None]) {
            rows.push(simulate(&events, warm, kib * 1024, policy)?);
        }
        results[order] = json!(rows);
    }
    println!("{results}");
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn reject_invalid_orders() {
        let e = study::trace(Profile::TINY, 42, "mixed").unwrap();
        let data = "seq,dataset,relation,block,dispatch,lookup,x\n".to_string()
            + &format!(
                "0,1,1,{},1,2,x\n1,1,1,{},3,4,x",
                e[0].key.block, e[1].key.block
            );
        assert!(orders(&data, &e[..2], 1).is_ok());
        assert!(orders(&data, &e, 1).is_err());
        for v in ["2,4", "4,3", "0,3"] {
            assert!(orders(&data.replace("3,4,x", v), &e[..2], 1).is_err());
        }
    }
}
