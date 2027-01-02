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
            policy <= 7
                && (policy != 4 || (depth, lanes) == (16, 2))
                && writers <= depth
                && readers <= lanes
                && matches!(ms, 0 | 1 | 2 | 4 | 8)
        );
        Self {
            policy,
            writers,
            readers,
            duration: ms as u64 * 1_000_000,
        }
    }
    pub(super) fn key(self) -> u64 {
        1 + self.policy as u64
            + ((self.writers as u64) << 4)
            + ((self.readers as u64) << 10)
            + (self.duration << 16)
    }
    pub(super) fn precheck(self) -> bool {
        self.policy == 5
    }
    pub(super) fn delay(self, id: usize) -> u64 {
        if id < self.writers { self.duration } else { 0 }
    }
}

fn blocked(page: &[super::A; super::WORDS], header: u64, fill: u64) -> bool {
    let (blocks, []) = page.as_chunks::<8>() else {
        unreachable!()
    };
    let mut diff: [u64; 8] =
        std::array::from_fn(|j| blocks[0][j].load(Relaxed) ^ if j == 0 { header } else { fill });
    for block in &blocks[1..] {
        for j in 0..8 {
            diff[j] |= block[j].load(Relaxed) ^ fill;
        }
    }
    diff.into_iter().any(|b| b != 0)
}

fn claim(state: &super::A, expected: u64, reader: usize) -> bool {
    matches!(expected, READY | FULL)
        && state
            .compare_exchange(expected, 4 + reader as u64, AcqRel, Relaxed)
            .is_ok()
}

impl Run<'_> {
    pub(super) fn assist(&self, reader: usize, trial: Trial) -> String {
        let stride = self.depth.max(self.lanes);
        let mut heads: [usize; 16] = std::array::from_fn(|k| k);
        let mut cursor = reader;
        let mut private: [usize; 8] = std::array::from_fn(|k| reader + 2 * k);
        let mut next = 0;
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
            let legacy = trial.policy == 4;
            if legacy && rows.len() == COUNT / self.lanes {
                break;
            }
            let mut selected = None;
            if legacy {
                let i = self.ready_head(&mut private, &mut next);
                selected = Some((i, m.entries[i].state.load(Acquire)));
            }
            let mut pending = false;
            // DONE is released only after all pages are returned. Each reader
            // advances its own private cursor. The first unfinished ordinal
            // of a stream is the only one eligible for a claim.
            let local_first = matches!(trial.policy, 2 | 7);
            for pass in 0..if legacy {
                0
            } else if local_first {
                2
            } else {
                1
            } {
                for off in 0..stride {
                    let k = (cursor + off) % stride;
                    let local = k % self.lanes == reader;
                    if trial.policy == 0 && !local || local_first && local != (pass == 0) {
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
                        // A second publication is only a selection hint.
                        // The CAS below still decides the exact owner.
                        if trial.policy == 7
                            && !local
                            && (*head + stride >= COUNT
                                || m.entries[*head + stride].state.load(Relaxed) == 0)
                        {
                            continue;
                        }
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
            let expected = if legacy { state } else { 4 + reader as u64 };
            // Acquire the exact READY/FULL release. A failed CAS entitles
            // the loser to nothing. Only this reader may now return pages.
            if !legacy && !claim(&entry.state, state, reader) {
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
                    if *p >= super::SIZE || m.owners[*p].load(Relaxed) != i as u64 + 1 {
                        std::process::exit(79)
                    }
                    let fill = u64::from_le_bytes([(j + 17 * id + i) as u8; 8]);
                    let header = (i * 256 + id) as u64;
                    if if trial.policy == 6 {
                        blocked(&m.data[*p], header, fill)
                    } else {
                        different(&m.data[*p], header, fill)
                    } {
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
                .compare_exchange(expected, DONE, Release, Relaxed)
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

#[cfg(test)]
mod tests {
    use super::super::{A, WORDS};
    use super::*;
    #[test]
    fn only_one_claim_and_no_revival() {
        for initial in [READY, FULL] {
            let state = A::new(initial);
            let start = std::sync::Barrier::new(4);
            std::thread::scope(|s| {
                let jobs: Vec<_> = (0..4)
                    .map(|id| {
                        let state = &state;
                        let start = &start;
                        s.spawn(move || {
                            start.wait();
                            claim(state, initial, id)
                        })
                    })
                    .collect();
                let winners: Vec<_> = jobs
                    .into_iter()
                    .enumerate()
                    .filter_map(|(id, j)| j.join().unwrap().then_some(id))
                    .collect();
                assert_eq!(winners.len(), 1);
                let owner = 4 + winners[0] as u64;
                assert!(
                    state
                        .compare_exchange(owner ^ 1, DONE, Release, Relaxed)
                        .is_err()
                );
                state
                    .compare_exchange(owner, DONE, Release, Relaxed)
                    .unwrap();
                assert!(!claim(&state, initial, 0));
                assert!(!claim(&state, DONE, 1));
                state.store(4 + initial, Release);
                assert!(!claim(&state, initial, 2));
            });
        }
    }

    #[test]
    fn every_word_contributes() {
        let page: [A; WORDS] = std::array::from_fn(|j| A::new(if j == 0 { 93 } else { 72 }));
        assert!(!blocked(&page, 93, 72));
        for w in &page {
            w.fetch_xor(1, Relaxed);
            assert!(blocked(&page, 93, 72));
            w.fetch_xor(1, Relaxed);
        }
    }
}
