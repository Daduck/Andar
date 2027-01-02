//! Local reference costs. Each process pair uses a dedicated mapping.
use super::{A, PAGE, load, map};
use std::hint::{black_box, spin_loop};
use std::sync::{Barrier, atomic::Ordering::*};
use std::thread;

const N: u64 = 100_000;

fn measure(label: &str, size: usize, work: u64, f: impl FnOnce()) {
    let c = load::cpu_ticks().1;
    let start = map::now();
    f();
    let elapsed = map::now() - start;
    let cost = if c >= 0 { load::cpu_ticks().1 - c } else { -1 };
    println!("{label} {size} {work} {elapsed} {cost}");
}

fn memory(bytes: usize) {
    let data = vec![37u64; bytes / 8];
    let mut dst = vec![91u64; bytes / 8];
    let payload = 128 << 20;
    let loops = payload / bytes;
    for label in ["read", "write", "copy", "pages", "verify"] {
        measure(label, bytes, payload as u64, || {
            for _ in 0..loops {
                let src = black_box(&data[..]);
                let out = black_box(&mut dst[..]);
                match label {
                    "read" => assert_eq!(src.iter().sum::<u64>(), 37 * src.len() as u64),
                    "write" => out.fill(black_box(37)),
                    "copy" => out.copy_from_slice(src),
                    "pages" => {
                        for (a, b) in out
                            .as_chunks_mut::<{ PAGE / 8 }>()
                            .0
                            .iter_mut()
                            .zip(src.as_chunks::<{ PAGE / 8 }>().0)
                        {
                            black_box(a).copy_from_slice(black_box(b));
                        }
                    }
                    "verify" => assert!(src == out),
                    _ => unreachable!(),
                }
                black_box(out);
            }
        });
        if label != "read" {
            assert!(data == dst);
        }
        if label == "write" || label == "copy" {
            dst.fill(91);
        }
    }
}

fn atomic(threads: usize, shared: bool) {
    let counters: [super::Line; 4] = std::array::from_fn(|_| super::Line(A::new(0)));
    let barrier = Barrier::new(threads + 1);
    let finish = Barrier::new(threads + 1);
    thread::scope(|s| {
        for id in 0..threads {
            let slot = &counters[if shared { 0 } else { id }].0;
            let (start, end) = (&barrier, &finish);
            s.spawn(move || {
                start.wait();
                for _ in 0..N {
                    slot.fetch_add(1, Relaxed);
                }
                end.wait();
            });
        }
        let start = map::now();
        barrier.wait();
        finish.wait();
        println!(
            "{} {threads} {} {} -1",
            if shared { "shared" } else { "separate" },
            N * threads as u64,
            map::now() - start
        );
    });
    assert_eq!(
        counters.iter().map(|x| x.0.load(Relaxed)).sum::<u64>(),
        N * threads as u64
    );
}

fn wait(word: &A, value: u64) {
    while word.load(Acquire) != value {
        spin_loop();
    }
}

pub(super) fn pong(word: &A) {
    word.store(1, Release);
    for i in 1..=N {
        wait(word, 2 * i);
        word.store(2 * i + 1, Release);
    }
}

pub(super) fn ping(word: &A, label: &str) {
    wait(word, 1);
    measure(label, 2, N, || {
        for i in 1..=N {
            word.store(2 * i, Release);
            wait(word, 2 * i + 1);
        }
    });
}

pub(super) fn local() {
    for size in [PAGE, 64 << 20] {
        memory(size);
    }
    for n in [1, 2, 4] {
        atomic(n, false);
        atomic(n, true);
    }
    let word = A::new(0);
    thread::scope(|s| {
        s.spawn(|| pong(&word));
        ping(&word, "thread");
    });
}
