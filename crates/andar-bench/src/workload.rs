pub mod study;
use andar_core::{Key, PAGE};
use std::io::{self, Error, ErrorKind};

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
pub enum Case {
    Alone,
    Mixed,
    Shift,
    Uniform,
    Scan,
}

impl Case {
    pub const ALL: [Self; 5] = [
        Self::Alone,
        Self::Mixed,
        Self::Shift,
        Self::Uniform,
        Self::Scan,
    ];
    pub fn name(self) -> &'static str {
        match self {
            Self::Alone => "alone",
            Self::Mixed => "mixed",
            Self::Shift => "shift",
            Self::Uniform => "uniform",
            Self::Scan => "scan",
        }
    }
}

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Profile {
    pub name: &'static str,
    pub half: u32,
    pub hot: u32,
    pub slots: usize,
    pub points: u32,
}

impl Profile {
    pub const SMALL: Self = Self {
        name: "small",
        half: 32768,
        hot: 2048,
        slots: 4096,
        points: 100000,
    };
    pub const TINY: Self = Self {
        name: "tiny",
        half: 256,
        hot: 16,
        slots: 32,
        points: 1000,
    };
    pub fn parse(name: &str) -> io::Result<Self> {
        match name {
            "small" => Ok(Self::SMALL),
            "tiny" => Ok(Self::TINY),
            _ => Err(Error::new(
                ErrorKind::InvalidInput,
                "expected small or tiny",
            )),
        }
    }
    pub fn warm(self) -> u32 {
        self.points / 5
    }
}

struct SplitMix64(u64);
impl SplitMix64 {
    fn next(&mut self) -> u64 {
        self.0 = self.0.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.0;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }
    fn below(&mut self, limit: u32) -> u32 {
        let n = u64::from(limit);
        loop {
            let x = self.next();
            if x >= n.wrapping_neg() % n {
                return (x % n) as u32;
            }
        }
    }
}

pub fn identity(key: Key) -> u64 {
    (u64::from(key.dataset) << 48) | (u64::from(key.relation) << 32) | u64::from(key.block)
}

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
pub struct Event {
    pub seq: u32,
    pub key: Key,
    pub expected: u64,
}

pub fn generate(p: Profile, seed: u64, case: Case) -> Vec<Event> {
    let mut trace = Vec::new();
    let mut push = |dataset, block| {
        let key = Key {
            dataset,
            relation: 1,
            block,
        };
        trace.push(Event {
            seq: trace.len() as u32,
            key,
            expected: identity(key),
        });
    };
    if case == Case::Scan {
        for b in 0..p.half {
            push(2, b);
        }
        return trace;
    }
    let mut rng = SplitMix64(seed);
    let mut scanned = 0;
    for i in 0..p.warm() + p.points {
        let shifted = case == Case::Shift && i >= p.warm() + 3 * p.points / 4;
        let offset = if shifted { p.hot } else { 0 };
        let block = if case == Case::Uniform {
            rng.below(p.half)
        } else if rng.below(10) < 9 {
            offset + rng.below(p.hot)
        } else {
            let other = rng.below(p.half - p.hot);
            if other < offset { other } else { other + p.hot }
        };
        push(1, block);
        if matches!(case, Case::Mixed | Case::Shift) {
            let done = (i + 1)
                .saturating_sub(p.warm() + p.points / 4)
                .min(p.points / 2);
            let goal = u64::from(done) * u64::from(p.half) / u64::from(p.points / 2);
            while u64::from(scanned) < goal {
                push(2, scanned);
                scanned += 1;
            }
        }
    }
    trace
}

pub fn encode(p: Profile, seed: u64, case: Case) -> (Vec<u8>, Vec<u8>) {
    let mut trace = b"ANDTRC01".to_vec();
    for field in [1, 1, PAGE as u32, p.half * 2, p.hot, p.points, case as u32] {
        trace.extend(field.to_le_bytes());
    }
    trace.extend(seed.to_le_bytes());
    let mut oracle = Vec::new();
    for e in generate(p, seed, case) {
        for field in [e.seq, e.key.dataset, e.key.relation, e.key.block] {
            trace.extend(field.to_le_bytes());
        }
        oracle.extend(e.expected.to_le_bytes());
    }
    (trace, oracle)
}

pub fn decode(
    p: Profile,
    seed: u64,
    case: Case,
    trace: &[u8],
    oracle: &[u8],
) -> io::Result<Vec<Event>> {
    let (canonical, answers) = encode(p, seed, case);
    if trace != canonical || oracle != answers {
        return Err(Error::new(
            ErrorKind::InvalidData,
            format!("{} trace or oracle diverges from generator", case.name()),
        ));
    }
    Ok(trace[44..]
        .as_chunks::<16>()
        .0
        .iter()
        .zip(oracle.as_chunks::<8>().0.iter())
        .map(|(record, answer)| {
            let field = |i: usize| u32::from_le_bytes(record[i..i + 4].try_into().unwrap());
            Event {
                seq: field(0),
                key: Key {
                    dataset: field(4),
                    relation: field(8),
                    block: field(12),
                },
                expected: u64::from_le_bytes(*answer),
            }
        })
        .collect())
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn golden_and_schedule() {
        assert_eq!(SplitMix64(42).next(), 13679457532755275413);
        let p = Profile::SMALL;
        let mixed = generate(p, 42, Case::Mixed);
        let alone = generate(p, 42, Case::Alone);
        let (mut a, mut b) = (0usize, 0usize);
        for e in mixed {
            if e.key.dataset == 1 {
                assert_eq!(e.key, alone[a].key);
                assert_eq!(b, (a.saturating_sub(45000).min(50000) * 32768) / 50000);
                a += 1;
            } else {
                assert_eq!(b, e.key.block as usize);
                b += 1;
            }
        }
        assert_eq!((a, b), (120000, 32768));
    }
    #[test]
    fn reject_damage() {
        let p = Profile::TINY;
        let (t, mut a) = encode(p, 7, Case::Mixed);
        let read = |t: &[u8], a: &[u8]| decode(p, 7, Case::Mixed, t, a);
        assert_eq!(read(&t, &a).unwrap(), generate(p, 7, Case::Mixed));
        assert!(read(&t[1..], &a).is_err());
        a[0] ^= 1;
        assert!(read(&t, &a).is_err());
    }
}
