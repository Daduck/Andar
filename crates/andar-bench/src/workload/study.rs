//! Study v2 changes schedules independently of the frozen v1 trace and oracle.
use super::*;

pub const NAMES: [&str; 13] = [
    "mixed",
    "order-4",
    "order-16",
    "order-64",
    "shuffle",
    "repeat",
    "alternate",
    "shift-during",
    "shift-after",
    "recurring",
    "uniform",
    "alone",
    "order-32",
];

fn blocks(p: Profile, seed: u64, name: &str) -> Vec<u32> {
    let n = p.half;
    let mut list: Vec<_> = (0..n).collect();
    let group = match name {
        "order-4" => 4,
        "order-16" => 16,
        "order-32" => 32,
        "order-64" => 64,
        "shuffle" => n,
        _ => 0,
    };
    if group > 0 {
        let mut rng = SplitMix64(seed ^ 0x52324f5244455202);
        for chunk in list.chunks_mut(group as usize) {
            for i in (1..chunk.len()).rev() {
                chunk.swap(i, rng.below((i + 1) as u32) as usize);
            }
        }
    }
    let range = p.slots as u32 / 2;
    for (i, key) in list.iter_mut().enumerate() {
        let i = i as u32;
        *key = match name {
            "repeat" => i % range,
            "alternate" => i % range + (i / range % 2) * (n / 2),
            "recurring" if i.is_multiple_of(8) => (i / 8) % (p.hot / 8),
            _ => *key,
        }
    }
    list
}

pub fn trace(p: Profile, seed: u64, name: &str) -> io::Result<Vec<Event>> {
    if !NAMES.contains(&name) {
        return Err(Error::other("unknown study workload"));
    }
    let case = match name {
        "uniform" => Case::Uniform,
        "alone" => Case::Alone,
        "shift-after" => Case::Shift,
        _ => Case::Mixed,
    };
    let mut events = generate(p, seed, case);
    let order = blocks(p, seed, name);
    let mut a = 0;
    for event in &mut events {
        let k = &mut event.key;
        if k.dataset == 2 {
            k.block = order[k.block as usize];
        } else {
            if name == "shift-during" && a >= p.warm() + p.points / 2 {
                k.block = (k.block + p.hot) % p.half;
            }
            a += 1;
        }
        event.expected = identity(*k);
    }
    Ok(events)
}

pub fn encode(p: Profile, seed: u64, name: &str) -> io::Result<(Vec<u8>, Vec<u8>)> {
    let events = trace(p, seed, name)?;
    let mut bytes = b"ANDTRC02".to_vec();
    let id = NAMES.iter().position(|&n| n == name).unwrap();
    for x in [2, 1, PAGE as u32, p.half * 2, p.hot, p.points, id as u32] {
        bytes.extend(x.to_le_bytes());
    }
    bytes.extend(seed.to_le_bytes());
    let mut oracle = Vec::new();
    for e in events {
        for x in [e.seq, e.key.dataset, e.key.relation, e.key.block] {
            bytes.extend(x.to_le_bytes());
        }
        oracle.extend(e.expected.to_le_bytes());
    }
    Ok((bytes, oracle))
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn controls_preserve_identity_and_request_schedule() {
        let p = Profile::TINY;
        let base = generate(p, 42, Case::Mixed);
        for name in NAMES {
            let input = trace(p, 42, name).unwrap();
            assert_eq!(input, trace(p, 42, name).unwrap());
            assert_eq!(input.iter().filter(|e| e.key.dataset == 1).count(), 1200);
            for (i, e) in input.iter().enumerate() {
                assert_eq!(e.seq, i as u32);
                assert_eq!(e.expected, identity(e.key));
                assert!(e.key.block < p.half);
            }
            if ["alone", "uniform"].contains(&name) {
                assert_eq!(input.len(), 1200);
                continue;
            }
            assert_eq!(input.len(), base.len());
            for (a, b) in input.iter().zip(&base) {
                assert_eq!(a.key.dataset, b.key.dataset);
                if a.key.dataset == 1 && !name.starts_with("shift") {
                    assert_eq!(a, b);
                }
            }
            let mut b: Vec<_> = input
                .iter()
                .filter(|e| e.key.dataset == 2)
                .map(|e| e.key.block)
                .collect();
            if name.starts_with("order") || name == "shuffle" {
                assert_ne!(input, base);
                if let Some(size) = name.strip_prefix("order-") {
                    let n = size.parse::<u32>().unwrap();
                    assert!(b.iter().enumerate().all(|(i, k)| i as u32 / n == *k / n));
                }
                b.sort();
                assert_eq!(b, (0..p.half).collect::<Vec<_>>());
            }
            if name == "repeat" {
                assert_eq!(b[0], b[16]);
            }
            if name == "alternate" {
                assert_ne!(b[0], b[16]);
                assert_eq!(b[0], b[32]);
            }
            if name == "recurring" {
                assert_eq!(b[0], b[16]);
            }
        }
        assert!(trace(p, 42, "other").is_err());
    }
}
