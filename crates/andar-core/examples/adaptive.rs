//! Group model. Only the scorer sees true classes or future occurrences.
mod admission;
use admission::{Admission, RULES, Rule};
use andar_core::{
    Key,
    cache::{Cache, Policy},
};
use std::{
    collections::HashSet,
    time::{Duration, Instant},
};

const MIB: usize = 1 << 20;
const GROUP: usize = MIB / 2;

struct Offer {
    key: Key,
    point: bool,
    declared_scan: bool,
}

fn trace(name: &str, seed: usize, hot: usize, scan: usize) -> Vec<Offer> {
    let mut trace = Vec::new();
    let mut push = |dataset, block, point: bool| {
        let wrong = (trace.len() + seed).is_multiple_of(31);
        trace.push(Offer {
            key: Key {
                dataset,
                relation: 1,
                block: block as u32,
            },
            point,
            declared_scan: point == wrong,
        });
    };
    let other = if name == "competition" { hot / 16 } else { 0 };
    let mut major = 0;
    for i in 0..match name {
        "once" => scan,
        "rotate" => 5 * scan / 2,
        _ => 2 * scan,
    } {
        if other != 0 && i % 8 == 0 {
            push(2, hot - other + (i / 8 + seed) % other, true);
        } else {
            push(1, (major * 7919 + seed) % (hot - other), true);
            major += 1;
        }
        let offset = if name == "rotate" && (scan..2 * scan).contains(&i) {
            2 * scan - i - 1
        } else {
            i % scan
        };
        push(1, hot + (offset + seed * 17) % scan, false);
    }
    trace
}

#[derive(Default, Debug)]
struct Tenant {
    requests: usize,
    source: usize,
    points: usize,
    point_source: usize,
    hits: usize,
    reads: usize,
    writes: usize,
    fills: usize,
    wrong: usize,
    unused: usize,
    missed: usize,
    ram_evictions: usize,
    disk_evictions: usize,
}

fn simulate(
    offers: &[Offer],
    last: &[bool],
    rule: Rule,
    ram: usize,
    disk: usize,
    tenants: usize,
) -> (Vec<Tenant>, usize) {
    let mut controller = Admission::new(rule, ram, tenants);
    let mut memory = Cache::new(Policy::Lru, ram);
    let mut storage = Cache::new(Policy::Lru, disk);
    let mut stats = Vec::new();
    stats.resize_with(tenants, Tenant::default);
    for (r, terminal) in offers.iter().zip(last) {
        let key = r.key;
        let admit = controller.observe(key, r.declared_scan);
        let t = &mut stats[key.dataset as usize - 1];
        t.requests += 1;
        t.points += usize::from(r.point);
        t.wrong += usize::from(r.point == r.declared_scan);
        if memory.lookup(key).0.is_some() {
            t.hits += 1;
            continue;
        }
        if disk > 0 && storage.lookup(key).0.is_some() {
            t.reads += 1;
        } else {
            t.source += 1;
            t.point_source += usize::from(r.point);
            if admit && disk > 0 {
                t.writes += 1;
                t.disk_evictions += usize::from(storage.full());
                assert!(storage.fill(key, (), true));
            }
        }
        if admit {
            t.fills += 1;
            t.unused += usize::from(*terminal);
            t.ram_evictions += usize::from(memory.full());
            assert!(memory.fill(key, (), true));
        } else {
            t.missed += usize::from(!terminal);
        }
    }
    let resident = memory.keys().collect::<HashSet<_>>();
    let duplicates = storage.keys().filter(|k| resident.contains(k)).count();
    (stats, duplicates)
}

fn main() {
    let deadline = Instant::now() + Duration::from_secs(900);
    let mut tiny = false;
    let mut first = 54;
    for arg in std::env::args().skip(1) {
        match arg.as_str() {
            "--tiny" if !tiny => tiny = true,
            "--rotation" if first == 54 => first = 60,
            _ => panic!("expected --tiny and/or --rotation"),
        }
    }
    let (hot, scan) = if tiny { (16, 48) } else { (2048, 49152) };
    let mut budgets = Vec::new();
    if tiny {
        budgets.extend([(5, 0), (5, 9)]);
    } else {
        for mib in [128, 512, 1024, 2048, 4096, 8192, 16384] {
            budgets.extend([(mib, 0), (mib, mib * 2)]);
        }
        budgets.extend([(2048, 10240), (4096, 8192), (8192, 4096)]);
    }
    println!(
        "case,seed,mib,ssd,ram,disk,rule,copies,tenant,requests,source,points,point_source,hits,reads,writes,fills,wrong,unused,missed,ram_evictions,disk_evictions"
    );
    for name in ["once", "repeat", "rotate", "competition"] {
        let tenants = if name == "competition" { 2 } else { 1 };
        for seed in first..first + 6 {
            let offers = trace(name, seed, hot, scan);
            let mut seen = HashSet::new();
            let mut last = offers
                .iter()
                .rev()
                .map(|r| seen.insert(r.key))
                .collect::<Vec<_>>();
            last.reverse();
            for &(mib, ssd) in &budgets {
                let disk = ssd * MIB / GROUP;
                let ram = (mib * MIB - MIB - disk * 64 * 96) / (GROUP + 64 * 224 + 128);
                for rule in RULES {
                    assert!(Instant::now() < deadline);
                    let (stats, copies) = simulate(&offers, &last, rule, ram, disk, tenants);
                    for (i, t) in stats.iter().enumerate() {
                        println!(
                            "{name},{seed},{mib},{ssd},{ram},{disk},{rule:?},{copies},{},{},{},{},{},{},{},{},{},{},{},{},{},{}",
                            i + 1,
                            t.requests,
                            t.source,
                            t.points,
                            t.point_source,
                            t.hits,
                            t.reads,
                            t.writes,
                            t.fills,
                            t.wrong,
                            t.unused,
                            t.missed,
                            t.ram_evictions,
                            t.disk_evictions
                        );
                    }
                }
            }
        }
    }
}
