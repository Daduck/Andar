use crate::{Key, candidate::Detector};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Policy {
    Lru,
    Clock,
    ScanResistant,
}
impl Policy {
    pub const ALL: [Self; 3] = [Self::Lru, Self::Clock, Self::ScanResistant];
    pub fn name(self) -> &'static str {
        match self {
            Self::Lru => "lru",
            Self::Clock => "clock",
            Self::ScanResistant => "scan-resistant",
        }
    }
}

const NONE: usize = usize::MAX;
#[derive(Default, Clone, Copy)]
struct Slot {
    key: Key,
    chain: usize,
    prev: usize,
    next: usize,
    referenced: bool,
    pinned: bool,
}

/// Fixed arena with separate hash chains and an intrusive recency list.
/// Values must be inline to use the byte accounting below.
pub struct Cache<T> {
    policy: Policy,
    slots: Box<[Slot]>,
    buckets: Box<[usize]>,
    values: Box<[Option<T>]>,
    used: usize,
    oldest: usize,
    newest: usize,
    hand: usize,
    detector: Detector,
}

impl<T> Cache<T> {
    pub const PER_SLOT: usize = size_of::<Slot>() + size_of::<usize>() + size_of::<Option<T>>();
    pub fn new(policy: Policy, capacity: usize) -> Self {
        Self {
            policy,
            slots: vec![Slot::default(); capacity].into_boxed_slice(),
            buckets: vec![NONE; capacity].into_boxed_slice(),
            values: std::iter::repeat_with(|| None).take(capacity).collect(),
            used: 0,
            oldest: NONE,
            newest: NONE,
            hand: 0,
            detector: Detector::default(),
        }
    }
    pub fn allocated_bytes(&self) -> usize {
        size_of::<Self>() + Self::PER_SLOT * self.slots.len()
    }
    pub fn keys(&self) -> impl Iterator<Item = Key> + '_ {
        self.slots[..self.used].iter().map(|s| s.key)
    }
    fn bucket(&self, k: Key) -> usize {
        let hash =
            k.dataset.wrapping_mul(0x9e3779b9) ^ k.relation.wrapping_mul(0x85ebca6b) ^ k.block;
        hash as usize % self.slots.len()
    }
    fn find(&self, key: Key) -> Option<usize> {
        if self.used == 0 {
            return None;
        }
        let mut i = self.buckets[self.bucket(key)];
        while i != NONE {
            if self.slots[i].key == key {
                return Some(i);
            }
            i = self.slots[i].chain;
        }
        None
    }
    pub fn pin(&mut self, key: Key, pinned: bool) -> bool {
        if let Some(i) = self.find(key) {
            self.slots[i].pinned = pinned;
            true
        } else {
            false
        }
    }
    fn detach(&mut self, i: usize) {
        let Slot { prev, next, .. } = self.slots[i];
        if prev == NONE {
            self.oldest = next;
        } else {
            self.slots[prev].next = next;
        }
        if next == NONE {
            self.newest = prev;
        } else {
            self.slots[next].prev = prev;
        }
    }
    fn touch(&mut self, i: usize) {
        self.slots[i].referenced = true;
        if self.policy == Policy::Clock {
            return;
        }
        self.slots[i].prev = self.newest;
        self.slots[i].next = NONE;
        if self.newest == NONE {
            self.oldest = i;
        } else {
            self.slots[self.newest].next = i;
        }
        self.newest = i;
    }
    fn victim(&mut self) -> Option<usize> {
        if self.policy == Policy::Clock {
            for _ in 0..2 * self.used {
                let i = self.hand;
                self.hand = (i + 1) % self.used;
                let slot = &mut self.slots[i];
                if !slot.pinned && !std::mem::take(&mut slot.referenced) {
                    return Some(i);
                }
            }
        } else {
            let mut i = self.oldest;
            while i != NONE {
                if !self.slots[i].pinned {
                    return Some(i);
                }
                i = self.slots[i].next;
            }
        }
        None
    }
    /// Observe exactly once, even on hits. Retain the admission decision across I/O.
    pub fn lookup(&mut self, key: Key) -> (Option<&T>, bool) {
        let admit = self.policy != Policy::ScanResistant || self.detector.admit(key);
        if let Some(i) = self.find(key) {
            if self.policy != Policy::Clock {
                self.detach(i);
            }
            self.touch(i);
            (self.values[i].as_ref(), admit)
        } else {
            (None, admit)
        }
    }
    /// Returns false for a bypass, duplicate fill or fully pinned arena.
    pub fn fill(&mut self, key: Key, value: T, admit: bool) -> bool {
        if !admit || self.find(key).is_some() {
            return false;
        }
        let i = if self.used < self.slots.len() {
            self.used += 1;
            self.used - 1
        } else {
            let Some(i) = self.victim() else { return false };
            let bucket = self.bucket(self.slots[i].key);
            let successor = self.slots[i].chain;
            let mut link = &mut self.buckets[bucket];
            while *link != i {
                link = &mut self.slots[*link].chain;
            }
            *link = successor;
            if self.policy != Policy::Clock {
                self.detach(i);
            }
            i
        };
        let bucket = self.bucket(key);
        self.slots[i] = Slot {
            key,
            chain: self.buckets[bucket],
            ..Slot::default()
        };
        self.buckets[bucket] = i;
        self.values[i] = Some(value);
        self.touch(i);
        true
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn k(block: u32) -> Key {
        Key {
            dataset: 1,
            relation: 1,
            block,
        }
    }
    fn access(c: &mut Cache<Key>, key: Key) -> bool {
        let (found, admit) = c.lookup(key);
        if let Some(value) = found {
            assert_eq!(key, *value);
            true
        } else {
            c.fill(key, key, admit);
            false
        }
    }
    #[test]
    fn golden() {
        let mut lru = Cache::new(Policy::Lru, 3);
        assert_eq!(
            [0, 1, 2, 0, 3, 0, 1].map(|b| access(&mut lru, k(b))),
            [false, false, false, true, false, true, false]
        );
        let mut clock = Cache::new(Policy::Clock, 3);
        assert_eq!(
            [0, 1, 2, 0, 3, 0, 1].map(|b| access(&mut clock, k(b))),
            [false, false, false, true, false, false, false]
        );
    }
    #[test]
    fn budgets_and_identity() {
        for policy in Policy::ALL {
            for n in 0..=4 {
                let mut c = Cache::new(policy, n);
                assert_eq!(c.keys().count(), 0);
                assert!(!access(&mut c, k(0)));
                assert_eq!(access(&mut c, k(0)), n > 0);
                for i in 0..n {
                    let key = k(i as u32);
                    access(&mut c, key);
                    assert!(c.pin(key, true));
                }
                for key in [
                    Key { dataset: 2, ..k(0) },
                    Key {
                        relation: 2,
                        ..k(0)
                    },
                ] {
                    assert!(!access(&mut c, key));
                    assert!(!access(&mut c, key));
                }
                assert_eq!(c.keys().count(), n);
                if n > 0 {
                    assert!(c.pin(k(0), false));
                    assert!(!access(&mut c, k(12)));
                    assert!(access(&mut c, k(12)));
                }
            }
        }
    }
    #[test]
    fn candidate_observes_interleaved_streams_and_readmits_reuse() {
        let mut c = Cache::new(Policy::ScanResistant, 20);
        for b in 0..10 {
            access(&mut c, k(b));
            access(&mut c, Key { dataset: 2, ..k(1) });
        }
        assert_eq!(c.keys().count(), 8);
        assert!(!access(&mut c, k(8)));
        assert!(access(&mut c, k(8)));
    }
    #[test]
    fn collision_stress_against_naive_lru() {
        for n in 1..16 {
            let mut c = Cache::new(Policy::Lru, n);
            let mut order = Vec::new();
            for i in 0..10000u32 {
                let key = k((i.wrapping_mul(123456789) >> 26) % 23);
                assert_eq!(access(&mut c, key), order.contains(&key));
                order.retain(|v| *v != key);
                order.push(key);
                if order.len() > n {
                    order.remove(0);
                }
                assert_eq!(c.keys().count(), order.len());
            }
        }
    }
}
