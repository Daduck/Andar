//! Offline only. No relation files or database handles.
#[cfg(any(windows, target_os = "macos", target_os = "linux"))]
#[path = "page_queue/ipc.rs"]
mod ipc;
#[path = "page_queue/load.rs"]
mod load;
#[path = "page_queue/pool.rs"]
mod pool;
#[path = "page_queue/scheduled.rs"]
mod scheduled;
use andar_core::{PAGE, segments::Address};
use pool::{Key, Pool, Reject};
use std::{
    sync::{Barrier, atomic::Ordering::SeqCst},
    thread,
};

fn key(owner: usize, seq: usize, pages: usize) -> Key {
    Key {
        session: owner as u64 + 1,
        seq: seq as u64,
        handle_generation: 1 + seq as u64 / 8,
        epoch: 1,
        address: Address {
            tablespace: 1663,
            database: 1,
            relation: 2,
            fork: 0,
            block: (seq * 16) as u32,
        },
        pages,
    }
}

fn faults() {
    use Reject::*;
    let p = Pool::new(32, false);
    let k = key(0, 1, 16);
    let src: Vec<u8> = (0..16).flat_map(|i| [i; PAGE]).collect();
    let mut copies = 0;
    for cut in 0..=16 {
        let l = p.reserve(k).unwrap();
        let t = l.ticket();
        if cut == 0 {
            assert!(p.cancel(t));
        }
        let result = l.copy(Some(16), &src, |n| {
            copies += 1;
            if n == cut {
                assert!(p.cancel(t));
            }
        });
        assert!(matches!(result, Err(Cancelled)));
        assert!(!p.terminal(t, k, Some(16)));
        p.drained();
    }
    assert_eq!(copies, 136);
    for before in [true, false] {
        let l = p.reserve(k).unwrap();
        let t = l.ticket();
        let mut input = src.clone();
        if before {
            assert!(p.terminal(t, k, Some(3)));
        }
        let l = l.copy(Some(3), &input, |_| {}).unwrap();
        input.fill(254);
        if !before {
            assert!(p.terminal(t, k, Some(3)));
        }
        assert_eq!(l.compare(k, &src[..3 * PAGE]), Ok(3));
        assert!(!p.cancel(t));
    }
    let old = p.reserve(k).unwrap();
    let ticket = old.ticket();
    let pending = p.reserve(k).unwrap();
    assert!(matches!(p.reserve(k), Err(Full)));
    drop(old);
    let l = p.reserve(k).unwrap();
    assert!(!p.cancel(ticket));
    assert!(!p.terminal(ticket, k, Some(16)));
    let t = l.ticket();
    assert!(!p.terminal(t, Key { session: 2, ..k }, Some(16)));
    assert!(p.terminal(t, k, Some(16)));
    let l = l.copy(Some(16), &src, |_| {}).unwrap();
    assert!(p.cancel(t));
    assert_eq!(l.compare(k, &src), Err(Cancelled));
    drop(pending);
    p.drained();
    let l = p.reserve(k).unwrap();
    assert!(matches!(l.copy(None, &src, |_| panic!()), Err(Invalid)));
    let l = p.reserve(k).unwrap();
    assert!(p.terminal(l.ticket(), k, None));
    assert!(matches!(l.copy(Some(16), &src, |_| panic!()), Err(Failed)));
    for mode in 0..8 {
        let l = p.reserve(k).unwrap();
        let t = l.ticket();
        let l = l.copy(Some(16), &src, |_| {}).unwrap();
        if mode != 0 {
            assert!(p.terminal(t, k, Some(if mode == 1 { 15 } else { 16 })));
        }
        let mut reply = k;
        let mut bytes = src.clone();
        let expected = match mode {
            0 | 1 => Incomplete,
            2 => {
                assert!(!p.terminal(t, k, Some(16)));
                Invalid
            }
            3 => {
                bytes[PAGE + 1] ^= 1;
                Mismatch
            }
            4 => {
                reply.handle_generation += 1;
                Wrong
            }
            5 => {
                reply.address.block += 1;
                Wrong
            }
            6 => {
                reply.seq += 1;
                Wrong
            }
            _ => {
                bytes.pop();
                Incomplete
            }
        };
        assert_eq!(l.compare(reply, &bytes), Err(expected));
        p.drained();
    }

    // One observer loses its receiver. Dropping queued leases returns all pages.
    let (tx, rx) = std::sync::mpsc::sync_channel(2);
    for _ in 0..2 {
        tx.try_send(p.reserve(k).unwrap().copy(Some(16), &src, |_| {}).unwrap())
            .unwrap();
    }
    drop(rx);
    p.drained();

    for depth in [1, 4, 16] {
        let shared = Pool::new(512, false);
        let b = Barrier::new(depth);
        thread::scope(|s| {
            for owner in 0..depth {
                let (pool, barrier) = (&shared, &b);
                s.spawn(move || {
                    let mut source = vec![0; 16 * PAGE];
                    let mut expected = source.clone();
                    for seq in 0..32 {
                        for (offset, block) in
                            source.as_chunks_mut::<PAGE>().0.iter_mut().enumerate()
                        {
                            block.fill((seq + owner * 17 + offset) as u8);
                        }
                        let id = key(owner, seq, 16);
                        let l = pool.reserve(id).unwrap();
                        let token = l.ticket();
                        barrier.wait();
                        let l = l.copy(Some(16), &source, |_| {}).unwrap();
                        assert!(pool.terminal(token, id, Some(16)));
                        source.fill(255);
                        for (index, byte) in expected.iter_mut().enumerate() {
                            *byte = (id.seq + (id.session - 1) * 17 + (index / PAGE) as u64) as u8;
                        }
                        assert_ne!(source, expected);
                        assert_eq!(l.compare(id, &expected), Ok(16));
                        assert!(!pool.cancel(token));
                    }
                });
            }
        });
        shared.drained();
        assert_eq!(shared.peak(), 16 * depth);
        assert!(shared.metadata() < 512 * 128);
    }

    for _ in 0..64 {
        let l = p.reserve(k).unwrap().copy(Some(16), &src, |_| {}).unwrap();
        let t = l.ticket();
        assert!(p.terminal(t, k, Some(16)));
        let start = Barrier::new(2);
        thread::scope(|s| {
            let cancel = s.spawn(|| {
                start.wait();
                p.cancel(t)
            });
            start.wait();
            let compared = l.compare(k, &src);
            assert_eq!(
                compared,
                if cancel.join().unwrap() {
                    Err(Cancelled)
                } else {
                    Ok(16)
                }
            );
        });
        p.drained();
    }
    for (before, after) in [(1, 2), (2, 3), (3, 0)] {
        let id = Key { epoch: before, ..k };
        let l = p.reserve(id).unwrap().copy(Some(16), &src, |_| {}).unwrap();
        assert!(p.terminal(l.ticket(), id, Some(16)));
        p.epoch.store(after, SeqCst);
        assert_eq!(l.compare(id, &src), Err(Changed));
    }
    p.drained();
    println!(
        "overlap_pages=10752 prefix_pages=6 cancel_boundaries=17 cancel_races=64 rejected_replies=8 publication_changes=3 pending=0"
    );
}

fn main() {
    match std::env::args().nth(1).as_deref() {
        Some("faults") => faults(),
        #[cfg(any(windows, target_os = "macos", target_os = "linux"))]
        Some("ipc") => ipc::run(&std::env::args().skip(2).collect::<Vec<_>>()),
        Some("scheduled") => scheduled::run(&std::env::args().skip(2).collect::<Vec<_>>()),
        Some("load") => load::run(&std::env::args().skip(2).collect::<Vec<_>>()),
        Some("crash") => {
            let p = Pool::new(32, false);
            let _lease = p.reserve(key(0, 1, 16)).unwrap();
            assert_eq!(p.used(), 16);
            std::process::exit(73)
        }
        _ => panic!("expected faults, crash, scheduled or load"),
    }
}
