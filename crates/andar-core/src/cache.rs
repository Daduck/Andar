use crate::{
    Key,
    candidate::Detector,
    reuse::{Setting, Tracker},
};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Policy {
    Lru,
    Clock,
    ScanResistant,
    Window32,
    Resident2q,
    W16T4,
    Q8,
    W8T4,
    Q2,
    W32T16,
    Q12,
    W16T8,
    Q14,
    W8T6,
    Q15,
    W32T4,
    W16T12,
    Reuse(Setting),
}
impl Policy {
    pub const SEARCH: [Self; 12] = [
        Self::W16T4,
        Self::Q8,
        Self::W8T4,
        Self::Q2,
        Self::W32T16,
        Self::Q12,
        Self::W16T8,
        Self::Q14,
        Self::W8T6,
        Self::Q15,
        Self::W32T4,
        Self::W16T12,
    ];
    pub fn named(name: &str) -> Option<Self> {
        Self::STUDY
            .into_iter()
            .chain(Self::SEARCH)
            .find(|p| p.name() == name)
            .or_else(|| Setting::named(name).map(Self::Reuse))
    }
    pub fn history_bytes(self) -> usize {
        match self {
            Self::Reuse(s) => s.bytes(),
            _ => 0,
        }
    }
    fn probation(self) -> Option<usize> {
        match self {
            Self::Resident2q => Some(4),
            Self::Reuse(s) => s.probation(),
            Self::Q8 => Some(8),
            Self::Q2 => Some(2),
            Self::Q12 => Some(12),
            Self::Q14 => Some(14),
            Self::Q15 => Some(15),
            _ => None,
        }
    }
    fn window(self) -> Option<(u32, u32)> {
        match self {
            Self::Window32 => Some((32, 8)),
            Self::W16T4 => Some((16, 4)),
            Self::W8T4 => Some((8, 4)),
            Self::W32T16 => Some((32, 16)),
            Self::W16T8 => Some((16, 8)),
            Self::W8T6 => Some((8, 6)),
            Self::W32T4 => Some((32, 4)),
            Self::W16T12 => Some((16, 12)),
            _ => None,
        }
    }
    pub const STUDY: [Self; 5] = [
        Self::Lru,
        Self::Clock,
        Self::ScanResistant,
        Self::Window32,
        Self::Resident2q,
    ];
    /// Frozen v1 set. Use STUDY for the expanded policy matrix.
    pub const ALL: [Self; 3] = [Self::Lru, Self::Clock, Self::ScanResistant];
    pub fn name(self) -> &'static str {
        match self {
            Self::Lru => "lru",
            Self::Clock => "clock",
            Self::ScanResistant => "scan-resistant",
            Self::Window32 => "window-32",
            Self::Resident2q => "resident-2q",
            Self::W16T4 => "w16t4",
            Self::Q8 => "q8",
            Self::W8T4 => "w8t4",
            Self::Q2 => "q2",
            Self::W32T16 => "w32t16",
            Self::Q12 => "q12",
            Self::W16T8 => "w16t8",
            Self::Q14 => "q14",
            Self::W8T6 => "w8t6",
            Self::Q15 => "q15",
            Self::W32T4 => "w32t4",
            Self::W16T12 => "w16t12",
            Self::Reuse(s) => s.name(),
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

// Charge the same inline history to all policies and preserve v1 capacity.
enum History {
    Streams(Detector),
    Second(Tracker),
    Probation {
        first: usize,
        last: usize,
        len: usize,
        tracker: Option<Tracker>,
    },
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
    history: History,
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
            history: match policy.probation() {
                Some(_) => History::Probation {
                    first: NONE,
                    last: NONE,
                    len: 0,
                    tracker: match policy {
                        Policy::Reuse(s) => Some(Tracker::new(s, capacity)),
                        _ => None,
                    },
                },
                None => match policy {
                    Policy::Reuse(s) if s.second() => History::Second(Tracker::new(s, capacity)),
                    _ => History::Streams(Detector::default()),
                },
            },
        }
    }
    pub fn allocated_bytes(&self) -> usize {
        size_of::<Self>()
            + Self::PER_SLOT * self.slots.len()
            + self.tracker().map_or(0, Tracker::bytes)
    }
    fn tracker(&self) -> Option<&Tracker> {
        match &self.history {
            History::Probation { tracker, .. } => tracker.as_ref(),
            History::Second(t) => Some(t),
            _ => None,
        }
    }
    pub fn history_returns(&self) -> usize {
        self.tracker().map_or(0, |t| t.returns)
    }
    pub fn capacity(&self) -> usize {
        self.slots.len()
    }
    pub fn full(&self) -> bool {
        self.used == self.slots.len()
    }
    pub fn keys(&self) -> impl Iterator<Item = Key> + '_ {
        self.slots[..self.used].iter().map(|s| s.key)
    }
    fn bucket(&self, k: Key) -> usize {
        let hash =
            k.dataset.wrapping_mul(0x9e3779b9) ^ k.relation.wrapping_mul(0x85ebca6b) ^ k.block;
        hash as usize % self.slots.len()
    }
    pub(crate) fn find(&self, key: Key) -> Option<usize> {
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
        let (first, last) = match &mut self.history {
            History::Probation {
                first, last, len, ..
            } if !self.slots[i].referenced => {
                *len -= 1;
                (first, last)
            }
            _ => (&mut self.oldest, &mut self.newest),
        };
        if prev == NONE {
            *first = next;
        } else {
            self.slots[prev].next = next;
        }
        if next == NONE {
            *last = prev;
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
    fn unpinned(&self, mut i: usize) -> Option<usize> {
        while i != NONE {
            if !self.slots[i].pinned {
                return Some(i);
            }
            i = self.slots[i].next;
        }
        None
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
            return None;
        }
        if let History::Probation { first, len, .. } = self.history {
            let limit = self.tracker().map_or_else(
                || self.slots.len() * self.policy.probation().unwrap() / 16,
                Tracker::limit,
            );
            let (a, b) = if len > limit {
                (first, self.oldest)
            } else {
                (self.oldest, first)
            };
            return self.unpinned(a).or_else(|| self.unpinned(b));
        }
        let mut victim = self.unpinned(self.oldest)?;
        if let Policy::Reuse(setting) = self.policy {
            for _ in 0..setting.skips() {
                if !std::mem::take(&mut self.slots[victim].referenced) {
                    break;
                }
                let Some(next) = self.unpinned(self.slots[victim].next) else {
                    break;
                };
                victim = next;
            }
        }
        Some(victim)
    }
    /// Observe exactly once, even on hits. Retain the admission decision across I/O.
    pub fn lookup(&mut self, key: Key) -> (Option<&T>, bool) {
        let (hit, admit, _) = self.lookup_detail(key);
        (hit, admit)
    }
    /// The final flag indicates a detector discontinuity after stream initialization.
    pub fn lookup_detail(&mut self, key: Key) -> (Option<&T>, bool, bool) {
        let (admit, reset) = match &mut self.history {
            History::Streams(d) if self.policy == Policy::ScanResistant => d.observe(key),
            History::Streams(d) => match self.policy.window() {
                Some((width, threshold)) => d.window(key, width, threshold),
                None => (true, false),
            },
            _ => (true, false),
        };
        if let Some(i) = self.find(key) {
            if self.policy != Policy::Clock {
                self.detach(i);
            }
            self.touch(i);
            (self.values[i].as_ref(), admit, reset)
        } else {
            let hot = matches!(self.policy, Policy::Reuse(s) if s.weighs())
                && self.full()
                && self
                    .unpinned(self.oldest)
                    .is_some_and(|v| self.slots[v].referenced);
            let admit = match &mut self.history {
                History::Second(t) => t.admit(key, hot),
                _ => admit,
            };
            (None, admit, reset)
        }
    }
    /// Returns false for a bypass, duplicate fill or fully pinned arena.
    pub fn fill(&mut self, key: Key, value: T, admit: bool) -> bool {
        if !admit || self.find(key).is_some() {
            return false;
        }
        let mut promote = false;
        let i = if self.used < self.slots.len() {
            self.used += 1;
            self.used - 1
        } else {
            let Some(i) = self.victim() else { return false };
            if let History::Probation {
                tracker: Some(t), ..
            } = &mut self.history
            {
                promote = t.returning(key, self.slots.len());
                t.remember(self.slots[i].key, !self.slots[i].referenced);
            }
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
        if !promote
            && let History::Probation {
                first, last, len, ..
            } = &mut self.history
        {
            self.slots[i].prev = *last;
            self.slots[i].next = NONE;
            if *last == NONE {
                *first = i;
            } else {
                self.slots[*last].next = i;
            }
            *last = i;
            *len += 1;
        } else {
            self.touch(i);
            if matches!(self.policy, Policy::Reuse(s) if s.skips() != 0 || s.weighs()) {
                self.slots[i].referenced = false;
            }
        }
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
    fn protect_hits_without_evicting_pinned_pages() {
        for name in ["shield-1", "pace-2", "weigh-3"] {
            let mut c = Cache::new(Policy::named(name).unwrap(), 2);
            assert!(c.fill(k(1), k(1), true));
            assert!(access(&mut c, k(1)));
            assert!(c.fill(k(2), k(2), true));
            assert!(c.fill(k(3), k(3), true));
            if name == "shield-1" {
                assert!(access(&mut c, k(1)));
            }
            assert!(c.pin(k(3), true));
            assert!(c.fill(k(4), k(4), true));
            assert!(c.pin(k(4), true));
            assert!(!c.fill(k(5), k(5), true));
            assert!(access(&mut c, k(3)));
            assert!(access(&mut c, k(4)));
        }
    }
    #[test]
    fn bounded_reuse_and_pins() {
        for name in ["ghost-4096-2", "feedback-4096-4", "second-4096-0"] {
            let policy = Policy::named(name).unwrap();
            let mut c = Cache::new(policy, 3);
            assert_eq!(
                c.allocated_bytes(),
                Cache::<Key>::new(Policy::Lru, 3).allocated_bytes() + policy.history_bytes()
            );
            for i in 0..3 {
                assert!(!access(&mut c, k(i)));
                if name.starts_with("second") {
                    assert_eq!(c.keys().count(), i as usize);
                    assert!(!access(&mut c, k(i)));
                }
                assert!(c.pin(k(i), true));
            }
            assert!(!c.fill(k(10), k(10), true));
            assert!(c.pin(k(0), false));
            assert!(c.fill(k(3), k(3), true));
            assert!(!c.fill(k(3), k(3), true));
            assert!(c.fill(k(0), k(0), true));
            if name.starts_with("ghost") {
                assert!(c.slots[c.find(k(0)).unwrap()].referenced);
            }
            assert!(c.history_returns() > 0);
            for i in 0..3 {
                assert!(access(&mut c, k(i)));
            }
            for b in 0..5000 {
                access(&mut c, k((b * 17) % 47));
                assert!(access(&mut c, k(1)));
                assert!(access(&mut c, k(2)));
            }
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
        for policy in Policy::STUDY.into_iter().chain(Policy::SEARCH) {
            assert_eq!(Policy::named(policy.name()), Some(policy));
            for n in 0..=4 {
                let mut c = Cache::new(policy, n);
                assert_eq!(c.keys().count(), 0);
                assert!(!access(&mut c, k(0)));
                assert_eq!(access(&mut c, k(0)), n > 0);
                for i in 0..n {
                    let key = k(i as u32
                        * if Policy::SEARCH.contains(&policy) {
                            64
                        } else {
                            1
                        });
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
                    // Start a new stream run, so low thresholds can admit this page.
                    let key = k(if Policy::SEARCH.contains(&policy) {
                        1024
                    } else {
                        12
                    });
                    assert!(!access(&mut c, key));
                    assert!(access(&mut c, key));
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
    fn bounded_order_and_distinctness() {
        let mut c = Cache::<Key>::new(Policy::Window32, 8);
        for b in [7, 7, 5, 4, 0, 1, 2, 6] {
            assert!(c.lookup(k(b)).1);
        }
        assert!(!c.lookup(k(3)).1);
        assert!(c.lookup_detail(k(u32::MAX)).2);
        assert!(c.lookup_detail(k(0)).2);
        for b in 0..127 {
            c.lookup(k(b));
        }
        assert!(!c.lookup(k(127)).1);
        assert!(
            c.lookup(Key {
                dataset: 2,
                ..k(128)
            })
            .1
        );
    }
    #[test]
    fn search_windows_forget_distant_votes() {
        for (width, threshold) in Policy::SEARCH.into_iter().filter_map(Policy::window) {
            let mut d = Detector::default();
            for i in 0..threshold {
                assert_eq!(d.window(k(i), width, threshold).0, i + 1 < threshold);
            }
            assert!(d.window(k(width + threshold - 2), width, threshold).0);
        }
    }
    #[test]
    fn probation_matches_two_queue_model() {
        for policy in Policy::SEARCH
            .into_iter()
            .chain([Policy::Resident2q])
            .filter(|p| p.probation().is_some())
        {
            use std::collections::VecDeque;
            for n in 1..16 {
                let mut cache = Cache::new(policy, n);
                let mut fifo = VecDeque::new();
                let mut hot = VecDeque::new();
                for i in 0..10000u32 {
                    let key = k((i.wrapping_mul(123456789) >> 26) % 23);
                    let hit = access(&mut cache, key);
                    if let Some(idx) = fifo.iter().position(|v| *v == key) {
                        assert!(hit);
                        fifo.remove(idx);
                        hot.push_back(key);
                    } else if let Some(idx) = hot.iter().position(|v| *v == key) {
                        assert!(hit);
                        hot.remove(idx);
                        hot.push_back(key);
                    } else {
                        assert!(!hit);
                        if fifo.len() + hot.len() == n {
                            if fifo.len() > n * policy.probation().unwrap() / 16 {
                                fifo.pop_front();
                            } else {
                                hot.pop_front();
                            }
                        }
                        fifo.push_back(key);
                    }
                    assert_eq!(cache.keys().count(), fifo.len() + hot.len());
                }
            }
        }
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
