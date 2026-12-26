use crate::workload::{Case, Event, Profile, identity};
use andar_core::{
    PAGE,
    cache::{Cache, Policy},
};
use std::io;

#[derive(Default, Debug, Clone, Copy, PartialEq, Eq)]
pub struct Count {
    pub hits: u64,
    pub misses: u64,
    pub rereads: u64,
}
impl Count {
    fn observe(&mut self, hit: bool, repeat: bool) {
        self.hits += u64::from(hit);
        self.misses += u64::from(!hit);
        self.rereads += u64::from(repeat);
    }
    pub fn requests(self) -> u64 {
        self.hits + self.misses
    }
    pub fn bytes(self) -> u64 {
        self.misses * PAGE as u64
    }
}

pub const PERIODS: [&str; 5] = ["warm", "before", "during", "after", "recovery"];
#[derive(Debug, PartialEq, Eq)]
pub struct Trial {
    pub policy: Policy,
    pub case: Case,
    pub counts: [[Count; 2]; 5],
    pub total: Count,
    pub metadata: usize,
    pub windows: Vec<u32>,
    pub heat: Vec<[usize; 64]>,
    pub rereads: Vec<(u32, u32, u32)>,
}

pub fn replay(p: Profile, case: Case, policy: Policy, events: &[Event]) -> io::Result<Trial> {
    let mut cache = Cache::<u64>::new(policy, p.slots);
    let mut trial = Trial {
        policy,
        case,
        counts: Default::default(),
        total: Count::default(),
        metadata: cache.allocated_bytes() - p.slots * size_of::<u64>(),
        windows: vec![0; (p.points / 1000) as usize],
        heat: Vec::new(),
        rereads: Vec::new(),
    };
    let mut loaded = vec![false; p.half as usize * 2];
    let (mut a, mut b) = (0, 0);
    for e in events {
        let key = e.key;
        let db = key.dataset as usize - 1;
        let index = db * p.half as usize + key.block as usize;
        let (found, admit) = cache.lookup(key);
        let hit = found.is_some();
        let value = if let Some(value) = found {
            *value
        } else {
            let value = identity(key);
            cache.fill(key, value, admit);
            value
        };
        if value != e.expected {
            return Err(io::Error::other(format!(
                "wrong page at {}: {key:?}",
                e.seq
            )));
        }
        let repeat = !hit && loaded[index];
        loaded[index] = true;
        if repeat {
            trial.rereads.push((e.seq, key.dataset, key.block));
        }
        let period = if db == 1 {
            b += 1;
            2
        } else if a < p.warm() {
            0
        } else if a < p.warm() + p.points / 4 {
            1
        } else if a < p.warm() + 3 * p.points / 4 {
            2
        } else {
            3
        };
        trial.counts[period][db].observe(hit, repeat);
        if period != 0 {
            trial.total.observe(hit, repeat);
            if db == 0 {
                trial.windows[((a - p.warm()) / 1000) as usize] += u32::from(hit);
                if period == 3 && a - p.warm() - 3 * p.points / 4 < 1000 {
                    trial.counts[4][db].observe(hit, repeat);
                }
            }
        }
        if db == 0 {
            a += 1;
        }
        if matches!(case, Case::Mixed | Case::Shift)
            && ((db == 0 && a == p.warm() + p.points / 4)
                || (db == 1 && (b == p.half / 2 || b == p.half)))
        {
            let mut bins = [0; 64];
            for key in cache.keys() {
                bins[((key.dataset - 1) * 32 + key.block * 32 / p.half) as usize] += 1;
            }
            trial.heat.push(bins);
        }
    }
    let want_a = if case == Case::Scan {
        0
    } else {
        p.points + p.warm()
    };
    let want_b = if matches!(case, Case::Mixed | Case::Shift | Case::Scan) {
        p.half
    } else {
        0
    };
    if (a, b) != (want_a, want_b)
        || trial.total.requests() != u64::from(want_a.saturating_sub(p.warm()) + want_b)
        || cache.keys().count() > p.slots
    {
        return Err(io::Error::other("incomplete replay or excess residency"));
    }
    Ok(trial)
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::workload::generate;
    #[test]
    fn exact_totals_and_repeatability() {
        let p = Profile::SMALL;
        let mut events = generate(p, 42, Case::Mixed);
        for (policy, misses) in Policy::ALL.into_iter().zip([52809, 56498, 42169]) {
            let t = replay(p, Case::Mixed, policy, &events).unwrap();
            assert_eq!(t, replay(p, Case::Mixed, policy, &events).unwrap());
            assert_eq!(t.total.requests(), 132768);
            assert_eq!(t.total.misses, misses);
            assert_eq!(t.counts[2][1].misses, 32768);
            assert_eq!(t.counts[4][0].requests(), 1000);
            assert_eq!(t.total.bytes(), t.total.misses * 8192);
            assert_eq!(t.heat.len(), 3);
        }
        events.pop();
        assert!(replay(p, Case::Mixed, Policy::Lru, &events).is_err());
        events[0].expected ^= 1;
        assert!(
            replay(p, Case::Mixed, Policy::Lru, &events)
                .unwrap_err()
                .to_string()
                .contains("wrong page")
        );
    }
}
