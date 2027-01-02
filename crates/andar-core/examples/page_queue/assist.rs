//! Finite select/claim protocol. No lap reuse in this diagnostic.
use super::{
    AcqRel, Acquire, CLOSED, COUNT, CUT, DONE, FULL, READY, Relaxed, Release, Run, different, load,
};
use std::fmt::Write;

#[derive(Clone, Copy)]
pub(super) struct Trial {
    policy: usize,
    writers: usize,
    readers: usize,
    duration: u64,
}

impl Trial {
    pub(super) fn parse(text: &str, depth: usize, lanes: usize) -> Self {
        let v: Vec<usize> = text.split('-').map(|s| s.parse().unwrap()).collect();
        let [policy, writers, readers, ms] = v[..] else {
            panic!("trial")
        };
        assert!(
            policy <= 3 && writers <= depth && readers <= lanes && matches!(ms, 0 | 1 | 2 | 4 | 8)
        );
        Self {
            policy,
            writers,
            readers,
            duration: ms as u64 * 1_000_000,
        }
    }
    pub(super) fn delay(self, id: usize) -> u64 {
        if id < self.writers { self.duration } else { 0 }
    }
}

impl Run<'_> {
    pub(super) fn assist(&self, reader: usize, trial: Trial) -> String {
        let stride = self.depth.max(self.lanes);
        let mut heads: [usize; 16] = std::array::from_fn(|k| k);
        let mut cursor = reader;
        let mut rows = Vec::with_capacity(COUNT);
        let m = self.mem;
        let mut races = 0u64;
        let mut scans = 0u64;
        let cut = CUT as u64 * self.gap * 1000;
        let mut park = reader < trial.readers;
        let mut paused = (0, 0);
        let now = self.start();
        loop {
            if m.gate.0.load(Acquire) & CLOSED != 0 {
                std::process::exit(76);
            }
            if park && now() >= cut {
                paused.0 = now();
                self.wait(|| now() >= cut + trial.duration);
                paused.1 = now();
                park = false;
            }
            let mut selected = None;
            let mut pending = false;
            // DONE is released only after all pages are returned. Each reader
            // advances its own private cursor. The first unfinished ordinal
            // of a stream is the only one eligible for a claim.
            for pass in 0..if trial.policy == 2 { 2 } else { 1 } {
                for off in 0..stride {
                    let k = (cursor + off) % stride;
                    let local = k % self.lanes == reader;
                    if trial.policy == 0 && !local || trial.policy == 2 && local != (pass == 0) {
                        continue;
                    }
                    let head = &mut heads[k];
                    while *head < COUNT && m.entries[*head].state.load(Acquire) == DONE {
                        *head += stride;
                    }
                    if *head >= COUNT {
                        continue;
                    }
                    pending = true;
                    let state = m.entries[*head].state.load(Relaxed);
                    if !self.light {
                        scans += 1;
                    }
                    if matches!(state, READY | FULL) && selected.is_none_or(|(i, _)| *head < i) {
                        selected = Some((*head, state));
                        if trial.policy != 1 {
                            break;
                        }
                    }
                }
                if selected.is_some() {
                    break;
                }
            }
            let Some((i, state)) = selected else {
                if !pending {
                    break;
                }
                std::hint::spin_loop();
                continue;
            };
            let entry = &m.entries[i];
            let claim = 4 + reader as u64;
            // Acquire the exact READY/FULL release. A failed CAS entitles
            // the loser to nothing. Only this reader may now return pages.
            if entry
                .state
                .compare_exchange(state, claim, AcqRel, Relaxed)
                .is_err()
            {
                races += 1;
                continue;
            }
            let start = now();
            let id = i % self.depth;
            let width = self.width(i);
            let mut pages = [0; 16];
            if state == READY {
                self.pause(i, "reading");
                assert_eq!(entry.seq.load(Relaxed), i as u64);
                assert_eq!(entry.epoch.load(Relaxed), self.epoch);
                assert_eq!(entry.writer.load(Relaxed), id as u64);
                assert_eq!(entry.width.load(Relaxed), width as u64);
                for (j, p) in pages[..width].iter_mut().enumerate() {
                    *p = entry.pages[j].load(Relaxed) as usize;
                    assert_eq!(m.owners[*p].load(Relaxed), i as u64 + 1);
                    let fill = u64::from_le_bytes([(j + 17 * id + i) as u8; 8]);
                    if different(&m.data[*p], (i * 256 + id) as u64, fill) {
                        std::process::exit(77);
                    }
                    if j == 0 {
                        self.pause(i, "compare");
                    }
                }
                self.pause(i, "release");
            }
            let checked = if self.light { 0 } else { now() };
            if state == READY {
                self.release(i, &pages[..width]);
            }
            self.pause(i, "ack");
            let end = now();
            entry
                .state
                .compare_exchange(claim, DONE, Release, Relaxed)
                .unwrap();
            rows.push((i, state, width, start, checked, end));
            cursor = (i + 1) % stride;
        }
        let (cpu, cycles) = load::cpu_ticks();
        let mut out = format!(
            "actor {reader} {} {cpu} {cycles} {scans} {races} {} {}\n",
            self.epoch, paused.0, paused.1
        );
        writeln!(out, "count {}", rows.len()).unwrap();
        for (i, state, width, start, checked, end) in rows {
            writeln!(out, "ack {i} {state} {width} {start} {checked} {end}").unwrap();
        }
        out
    }
}
