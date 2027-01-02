//! Synthetic open-loop driver. No database or file handles on the copy path.
use super::{
    Pool, Reject, key, load,
    pool::{Lease, Scan, WIDTH},
};
use andar_core::PAGE;
use std::{
    sync::{Barrier, OnceLock, mpsc::sync_channel},
    thread,
    time::{Duration, Instant},
};

const COUNT: usize = 2048;

pub(super) fn owner(i: usize, depth: usize, mode: &str) -> usize {
    if mode == "skew" {
        if i.is_multiple_of(4) {
            (i / 4) % depth
        } else {
            0
        }
    } else {
        i % depth
    }
}

pub(super) fn run(args: &[String]) {
    let [depth, lanes, gap, seed, mode, strategy] = args else {
        panic!("producers consumers gap_us seed mode strategy");
    };
    let depth = depth.parse::<usize>().unwrap();
    let lanes = lanes.parse::<usize>().unwrap();
    let gap = gap.parse::<u64>().unwrap();
    let seed = seed.parse::<usize>().unwrap();
    assert!(matches!(depth, 1 | 4 | 16) && matches!(lanes, 1 | 2 | 4));
    assert!(matches!(gap, 2 | 10 | 50 | 200) && matches!(seed,900..=905|1001..=1005));
    assert!(matches!(
        mode.as_str(),
        "steady" | "burst" | "skew" | "slow" | "periodic" | "stalled"
    ));
    assert!(matches!(
        strategy.as_str(),
        "fixed" | "exact" | "check" | "light"
    ));
    let fixed = strategy == "fixed";
    let size = if fixed { 32 } else { 512 };
    let pool = Pool::new(size, fixed);
    let pool = &pool;
    let limit = if fixed { 2 } else { size };
    let ready = Barrier::new(depth + lanes);
    let release = Barrier::new(lanes + 1);
    let clock = OnceLock::new();
    let now = || clock.get_or_init(Instant::now).elapsed().as_nanos() as u64;
    let (writers, readers) = thread::scope(|s| {
        let mut readers = Vec::new();
        let mut channels = Vec::new();
        for _ in 0..lanes {
            let (tx, rx) = sync_channel::<Lease>(limit);
            channels.push(tx);
            let (ready, release) = (&ready, &release);
            readers.push(s.spawn(move || {
                let mut expected = vec![0; WIDTH * PAGE];
                let mut rows = Vec::with_capacity(COUNT / lanes);
                ready.wait();
                if mode == "stalled" {
                    release.wait();
                }
                for lease in rx {
                    let got = now();
                    let k = lease.key();
                    let i = k.seq as usize;
                    let id = owner(i, depth, mode);
                    if mode == "slow" {
                        thread::sleep(Duration::from_micros(100));
                    }
                    if mode == "periodic" && (i / lanes + 1).is_multiple_of(128) {
                        thread::sleep(Duration::from_millis(2));
                    }
                    let n = 1 + (i * 5 + (i / 16) * (2 * seed + 1) + seed) % WIDTH;
                    let bytes = &mut expected[..n * PAGE];
                    load::pattern(bytes, id, i);
                    assert_eq!(lease.compare(key(id, i, n), bytes), Ok(n));
                    rows.push((i, got, now()));
                }
                (rows, load::cpu_ticks())
            }));
        }
        let writers: Vec<_> = (0..depth)
            .map(|id| {
                let tx = channels.clone();
                let ready = &ready;
                s.spawn(move || {
                    let mut source = vec![0; WIDTH * PAGE];
                    let schedule: Vec<_> = (0..COUNT)
                        .filter(|&i| owner(i, depth, mode) == id)
                        .map(|i| {
                            let slot = if mode == "burst" { i - i % 32 } else { i };
                            (
                                i,
                                slot as u64 * gap * 1000,
                                1 + (i * 5 + (i / 16) * (2 * seed + 1) + seed) % WIDTH,
                            )
                        })
                        .collect();
                    let mut rows = Vec::with_capacity(schedule.len());
                    ready.wait();
                    now();
                    for (i, due, n) in schedule {
                        let k = key(id, i, n);
                        let src = &mut source[..n * PAGE];
                        load::pattern(src, id, i);
                        // Pacing is outside reservation and copy. Never rebase a late offer.
                        while now() < due {
                            std::hint::spin_loop();
                        }
                        let issue = now();
                        let mut scan = Scan::default();
                        let result = pool.scanned(k, strategy == "check", &mut scan);
                        let reserved = if strategy == "light" { 0 } else { now() };
                        let accepted = result.is_ok();
                        let used = pool.used();
                        let sent = match result {
                            Err(Reject::Full) => now(),
                            Err(e) => panic!("unexpected rejection {e:?}"),
                            Ok(l) => {
                                let t = l.ticket();
                                let lease = l.copy(Some(n), src, |_| {}).unwrap();
                                assert!(pool.terminal(t, k, Some(n)));
                                let sent = now();
                                tx[i % lanes].try_send(lease).unwrap();
                                sent
                            }
                        };
                        rows.push((i, due, n, issue, reserved, sent, accepted, used, scan));
                    }
                    (rows, now(), load::cpu_ticks())
                })
            })
            .collect();
        drop(channels);
        let writers: Vec<_> = writers.into_iter().map(|j| j.join().unwrap()).collect();
        if mode == "stalled" {
            release.wait();
        }
        let readers: Vec<_> = readers.into_iter().map(|j| j.join().unwrap()).collect();
        (writers, readers)
    });
    pool.drained();
    println!(
        "pool {} {} {}",
        pool.peak(),
        pool.metadata(),
        limit * lanes * size_of::<Lease>()
    );
    for (id, (rows, stop, (cpu, cycles))) in writers.into_iter().enumerate() {
        println!("producer {id} {stop} {cpu} {cycles}");
        for (i, due, n, issue, reserved, sent, ok, used, scan) in rows {
            println!(
                "offer {i} {due} {n} {issue} {reserved} {sent} {} {used} {} {} {}",
                u8::from(ok),
                scan.probes,
                scan.failed,
                scan.skipped
            );
        }
    }
    for (id, (rows, (cpu, cycles))) in readers.into_iter().enumerate() {
        println!("consumer {id} {cpu} {cycles}");
        for (i, got, done) in rows {
            println!("match {i} {got} {done}");
        }
    }
    load::sample_rss();
}
