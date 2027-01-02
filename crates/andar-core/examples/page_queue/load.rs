//! Closed-loop synthetic service. Never runs inside a storage callback.
use super::{
    Pool, Reject, key,
    pool::{Lease, WIDTH},
};
use andar_core::PAGE;
use std::{
    sync::{Barrier, OnceLock, mpsc::sync_channel},
    thread,
    time::{Duration, Instant},
};

const TOTAL: usize = 4096;

// Windows worker only. Query the calling thread, never a peer or foreign process.
#[cfg(windows)]
pub(super) fn cpu_ticks() -> (i64, i64) {
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn GetCurrentThread() -> isize;
        fn QueryThreadCycleTime(thread: isize, cycles: *mut u64) -> i32;
        fn GetThreadTimes(
            thread: isize,
            create: *mut u64,
            exit: *mut u64,
            kernel: *mut u64,
            user: *mut u64,
        ) -> i32;
    }
    let (mut created, mut exit, mut kernel, mut user) = (0, 0, 0, 0);
    // SAFETY: the pseudo handle stays in this thread. Four distinct,
    // aligned 8-byte output buffers live until this synchronous call returns.
    let ok = unsafe {
        GetThreadTimes(
            GetCurrentThread(),
            &mut created,
            &mut exit,
            &mut kernel,
            &mut user,
        )
    };
    assert_ne!(ok, 0);
    let mut cycles = 0;
    // SAFETY: this thread's pseudo handle and an aligned, live 8-byte output.
    assert_ne!(
        unsafe { QueryThreadCycleTime(GetCurrentThread(), &mut cycles) },
        0
    );
    ((kernel + user) as i64, cycles as i64)
}

#[cfg(not(windows))]
pub(super) fn cpu_ticks() -> (i64, i64) {
    (-1, -1)
}

struct Work<'a> {
    lease: Lease<'a>,
    start: u64,
    enqueued: u64,
}

pub(super) fn pattern(bytes: &mut [u8], owner: usize, seq: usize) {
    for (i, page) in bytes.as_chunks_mut::<PAGE>().0.iter_mut().enumerate() {
        page.fill((i + owner * 17 + seq) as u8);
        page[..8].copy_from_slice(&((seq * 256 + owner) as u64).to_le_bytes());
    }
}

pub(super) fn run(args: &[String]) {
    let [depth, capacity, policy, seed, mode] = args else {
        panic!("depth pages policy seed mode")
    };
    let depth = depth.parse::<usize>().unwrap();
    let capacity = capacity.parse::<usize>().unwrap();
    let seed = seed.parse::<usize>().unwrap();
    assert!(matches!(depth, 1 | 4 | 16) && (700..=705).contains(&seed));
    assert!(matches!(policy.as_str(), "fixed" | "exact"));
    assert!(matches!(
        mode.as_str(),
        "normal" | "slow" | "stalled" | "light"
    ));
    let fixed = policy == "fixed";
    let stalled = mode == "stalled";
    let sample = mode != "light";
    let consumers = depth.min(2);
    let pool = Pool::new(capacity, fixed);
    let limit = capacity / if fixed { WIDTH } else { 1 };
    let ready = Barrier::new(depth + consumers);
    let release = Barrier::new(consumers + 1);
    let clock = OnceLock::new();
    let now = || clock.get_or_init(Instant::now).elapsed().as_nanos() as u64;
    let (writers, readers) = thread::scope(|s| {
        let mut readers = Vec::new();
        let mut channels = Vec::new();
        for _ in 0..consumers {
            let (tx, rx) = sync_channel::<Work>(limit);
            channels.push(tx);
            let (ready, release) = (&ready, &release);
            readers.push(s.spawn(move || {
                let mut expected = vec![0; WIDTH * PAGE];
                let mut rows = Vec::with_capacity(TOTAL);
                ready.wait();
                if stalled {
                    release.wait();
                }
                for Work {
                    lease,
                    start,
                    enqueued,
                } in rx
                {
                    let received = if sample { now() } else { 0 };
                    let k = lease.key();
                    let owner = k.session as usize - 1;
                    let seq = k.seq as usize;
                    if mode == "slow" {
                        thread::sleep(Duration::from_micros(100));
                    }
                    let bytes = &mut expected[..k.pages * PAGE];
                    pattern(bytes, owner, seq);
                    assert_eq!(lease.compare(key(owner, seq, k.pages), bytes), Ok(k.pages));
                    rows.push((owner, seq, start, enqueued, received, now()));
                }
                (rows, cpu_ticks())
            }));
        }
        let writers: Vec<_> = (0..depth)
            .map(|owner| {
                let (ready, pool) = (&ready, &pool);
                let tx = channels[owner % consumers].clone();
                s.spawn(move || {
                    let mut source = vec![0; WIDTH * PAGE];
                    let mut rows = Vec::with_capacity(TOTAL / depth);
                    ready.wait();
                    now();
                    for seq in 0..TOTAL / depth {
                        let n = 1 + (seq * 5 + owner * 3 + seed) % WIDTH;
                        let k = key(owner, seq, n);
                        let src = &mut source[..n * PAGE];
                        pattern(src, owner, seq);
                        let start = if sample { now() } else { 0 };
                        match pool.reserve(k) {
                            Err(Reject::Full) => rows.push((seq, n, false, pool.used())),
                            Err(e) => panic!("unexpected rejection {e:?}"),
                            Ok(l) => {
                                let t = l.ticket();
                                let lease = l.copy(Some(n), src, |_| {}).unwrap();
                                assert!(pool.terminal(t, k, Some(n)));
                                rows.push((seq, n, true, pool.used()));
                                let enqueued = if sample { now() } else { 0 };
                                // The channel has one entry for every possible lease.
                                tx.try_send(Work {
                                    lease,
                                    start,
                                    enqueued,
                                })
                                .unwrap();
                            }
                        }
                    }
                    (rows, now(), cpu_ticks())
                })
            })
            .collect();
        drop(channels);
        let writers: Vec<_> = writers.into_iter().map(|j| j.join().unwrap()).collect();
        if stalled {
            release.wait();
        }
        let readers: Vec<_> = readers.into_iter().map(|j| j.join().unwrap()).collect();
        (writers, readers)
    });
    pool.drained();
    let descriptors = limit * consumers * size_of::<Work>();
    println!("pool {} {} {}", pool.peak(), pool.metadata(), descriptors);
    for (id, (rows, stop, (cpu, cycles))) in writers.into_iter().enumerate() {
        println!("producer {id} {stop} {cpu} {cycles}");
        for (seq, n, ok, used) in rows {
            println!("offer {id} {seq} {n} {} {used}", u8::from(ok));
        }
    }
    for (id, (rows, (cpu, cycles))) in readers.into_iter().enumerate() {
        println!("consumer {id} {cpu} {cycles}");
        for (owner, seq, start, queued, received, done) in rows {
            println!("match {owner} {seq} {start} {queued} {received} {done}");
        }
    }
    sample_rss();
}

pub(super) fn sample_rss() {
    // Hold the process while the external reviewer samples peak working set.
    if std::env::var_os("ANDAR_SAMPLE_RSS").is_some() {
        use std::io::Write;
        println!("sample");
        std::io::stdout().flush().unwrap();
        std::io::stdin().read_line(&mut String::new()).unwrap();
    }
}
