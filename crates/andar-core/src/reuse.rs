//! Bounded nonresident history. A collision loses a hint, never a page identity.
use crate::Key;

const NAMES: [&str; 60] = [
    "ghost-1024-2",
    "ghost-1024-6",
    "ghost-1024-9",
    "ghost-1024-12",
    "ghost-4096-2",
    "ghost-4096-6",
    "ghost-4096-9",
    "ghost-4096-12",
    "ghost-8192-2",
    "ghost-8192-6",
    "ghost-8192-9",
    "ghost-8192-12",
    "ghost-16384-2",
    "ghost-16384-6",
    "ghost-16384-9",
    "ghost-16384-12",
    "feedback-1024-1",
    "feedback-1024-4",
    "feedback-1024-16",
    "feedback-1024-64",
    "feedback-4096-1",
    "feedback-4096-4",
    "feedback-4096-16",
    "feedback-4096-64",
    "feedback-8192-1",
    "feedback-8192-4",
    "feedback-8192-16",
    "feedback-8192-64",
    "feedback-16384-1",
    "feedback-16384-4",
    "feedback-16384-16",
    "feedback-16384-64",
    "second-1024-0",
    "second-1024-8",
    "second-1024-32",
    "second-1024-128",
    "second-4096-0",
    "second-4096-8",
    "second-4096-32",
    "second-4096-128",
    "second-8192-0",
    "second-8192-8",
    "second-8192-32",
    "second-8192-128",
    "second-16384-0",
    "second-16384-8",
    "second-16384-32",
    "second-16384-128",
    "shield-1",
    "shield-2",
    "shield-4",
    "shield-8",
    "pace-2",
    "pace-4",
    "pace-8",
    "pace-16",
    "weigh-2",
    "weigh-3",
    "weigh-4",
    "weigh-5",
];

/// The private index can only be obtained from the reviewed table.
#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub struct Setting(u8);

impl Setting {
    pub fn named(name: &str) -> Option<Self> {
        NAMES.iter().position(|&n| n == name).map(|i| Self(i as u8))
    }
    pub fn name(self) -> &'static str {
        NAMES[self.0 as usize]
    }
    pub(crate) fn skips(self) -> usize {
        match self.0 {
            48..=51 => 1 << (self.0 - 48),
            _ => 0,
        }
    }
    pub(crate) fn weighs(self) -> bool {
        self.0 >= 56
    }
    fn entries(self) -> usize {
        if self.0 >= 48 {
            return 4096;
        }
        [1024, 4096, 8192, 16384][(self.0 as usize / 4) % 4]
    }
    pub fn bytes(self) -> usize {
        self.entries() * size_of::<Tag>()
    }
    pub(crate) fn second(self) -> bool {
        self.0 >= 32
    }
    pub(crate) fn probation(self) -> Option<usize> {
        match self.0 / 16 {
            0 => Some([2, 6, 9, 12][self.0 as usize % 4]),
            1 => Some(2),
            _ => None,
        }
    }
}

#[derive(Default, Clone, Copy)]
struct Tag {
    key: Key,
    probation: Option<bool>,
    touches: u8,
}

pub(crate) struct Tracker {
    setting: Setting,
    tags: Box<[Tag]>,
    limit: usize,
    misses: usize,
    pub returns: usize,
    runs: [(Key, u8); 8],
}

impl Tracker {
    pub fn new(setting: Setting, capacity: usize) -> Self {
        Self {
            setting,
            tags: vec![Tag::default(); setting.entries()].into_boxed_slice(),
            limit: capacity * setting.probation().unwrap_or_default() / 16,
            misses: 0,
            returns: 0,
            runs: [(Key::default(), 0); 8],
        }
    }
    fn entry(&mut self, key: Key) -> &mut Tag {
        let hash = key.dataset.wrapping_mul(0x9e3779b9)
            ^ key.relation.wrapping_mul(0x85ebca6b)
            ^ key.block;
        let index = hash as usize % self.tags.len();
        &mut self.tags[index]
    }
    fn take(&mut self, key: Key) -> Option<bool> {
        let tag = self.entry(key);
        if tag.key != key {
            return None;
        }
        let hit = tag.probation.take();
        self.returns += usize::from(hit.is_some());
        hit
    }
    pub fn remember(&mut self, key: Key, probation: bool) {
        *self.entry(key) = Tag {
            key,
            probation: Some(probation),
            touches: 1,
        };
    }
    /// Record first misses on lookup. A second miss may admit, but the
    /// flight table still decides who may publish a page.
    pub fn admit(&mut self, key: Key, hot: bool) -> bool {
        self.misses = self.misses.wrapping_add(1);
        let mode = self.setting.0;
        if mode >= 48 {
            let sample = self.misses.is_multiple_of(8);
            let mut required = 2;
            if (52..56).contains(&mode) {
                // A collision resets the run. Only prior miss addresses are visible.
                let bin = (key.dataset ^ key.relation.rotate_left(1)) as usize % self.runs.len();
                let (last, count) = &mut self.runs[bin];
                *count = if last.dataset == key.dataset
                    && last.relation == key.relation
                    && last.block.checked_add(1) == Some(key.block)
                {
                    count.saturating_add(1)
                } else {
                    1
                };
                *last = key;
                if *count >= 2 << (mode - 52) {
                    required = 3;
                }
            } else if hot && self.setting.weighs() {
                required = mode - 54;
            }
            let touches = self.entry(key).touches;
            let seen = self.take(key).is_some();
            let n = if seen { touches.saturating_add(1) } else { 1 };
            if n >= required || (sample && !(hot && self.setting.weighs())) {
                return true;
            }
            self.remember(key, false);
            self.entry(key).touches = n;
            return false;
        }
        let period = [0, 8, 32, 128][self.setting.0 as usize % 4];
        if self.take(key).is_some() || (period > 0 && self.misses.is_multiple_of(period)) {
            return true;
        }
        self.remember(key, false);
        false
    }
    /// Called only when a distinct fill has a free or unpinned slot.
    pub fn returning(&mut self, key: Key, capacity: usize) -> bool {
        let Some(probation) = self.take(key) else {
            return false;
        };
        if self.setting.0 < 16 {
            return true;
        }
        let step = [1, 4, 16, 64][self.setting.0 as usize % 4];
        self.limit = if probation {
            self.limit
                .saturating_add(step)
                .min(capacity.saturating_sub(1))
        } else {
            self.limit.saturating_sub(step)
        };
        false
    }
    pub fn limit(&self) -> usize {
        self.limit
    }
    pub fn bytes(&self) -> usize {
        size_of_val(&*self.tags)
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    fn k(block: u32) -> Key {
        Key {
            block,
            ..Key::default()
        }
    }
    #[test]
    fn pace_resets_and_cost_tracks_real_touches() {
        let mut t = Tracker::new(Setting::named("pace-2").unwrap(), 10);
        for b in 0..3 {
            assert!(!t.admit(k(b), false));
        }
        assert!(t.admit(k(0), false));
        assert!(!t.admit(k(1), false));
        assert!(t.admit(k(1), false));
        let mut t = Tracker::new(Setting::named("weigh-4").unwrap(), 10);
        for _ in 0..3 {
            assert!(!t.admit(k(1), true));
        }
        assert!(t.admit(k(1), true));
        assert!(!t.admit(k(2), false));
        assert!(t.admit(k(2), false));
    }
    #[test]
    fn charge_all_settings_and_bound_feedback() {
        assert_eq!(size_of::<Tag>(), 16);
        assert!(Setting::named("ghost-0-0").is_none());
        for name in NAMES {
            let s = Setting::named(name).unwrap();
            assert_eq!(s.name(), name);
            let mut t = Tracker::new(s, 32);
            assert_eq!(s.bytes(), t.bytes());
            t.remember(k(0), true);
            t.remember(k(s.entries() as u32), false);
            assert_eq!(t.take(k(0)), None);
            if name.starts_with("feedback") {
                for flag in [true, false] {
                    for _ in 0..40 {
                        t.remember(k(0), flag);
                        assert!(!t.returning(k(0), 32));
                    }
                    assert_eq!(t.limit(), if flag { 31 } else { 0 });
                }
            }
        }
    }
}
