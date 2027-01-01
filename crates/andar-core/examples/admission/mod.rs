//! Experimental online controller, independent of generator and scoring.
use andar_core::{
    Key,
    cache::{Cache, Policy},
};

#[derive(Clone, Copy, PartialEq, Eq, Debug)]
pub enum Rule {
    Lru,
    Bypass,
    Second,
    Adaptive,
}

pub const RULES: [Rule; 4] = [Rule::Lru, Rule::Bypass, Rule::Second, Rule::Adaptive];

pub struct Admission {
    rule: Rule,
    tenants: Vec<(Cache<()>, u8)>,
}

impl Admission {
    pub fn new(rule: Rule, ram_groups: usize, tenants: usize) -> Self {
        assert!((1..=2).contains(&tenants) && ram_groups > 0);
        const { assert!(Cache::<()>::PER_SLOT <= 64) };
        Self {
            rule,
            tenants: (0..tenants)
                .map(|_| (Cache::new(Policy::Lru, 2 * ram_groups / tenants), 0))
                .collect(),
        }
    }

    pub fn observe(&mut self, group: Key, scan: bool) -> bool {
        if !scan || self.rule == Rule::Lru {
            return true;
        }
        if self.rule == Rule::Bypass {
            return false;
        }
        let (history, remaining) = &mut self.tenants[group.dataset as usize - 1];
        if history.lookup(group).0.is_some() {
            *remaining = 7;
            return true;
        }
        assert!(history.fill(group, (), true));
        let allow = *remaining > 0 && self.rule == Rule::Adaptive;
        *remaining = remaining.saturating_sub(1);
        allow
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    #[test]
    fn permission_is_local_and_expires() {
        let mut a = Admission::new(Rule::Adaptive, 3, 2);
        let k = |dataset, block| Key {
            dataset,
            block,
            relation: 1,
        };
        assert!(!a.observe(k(1, 0), true));
        assert!(a.observe(k(1, 0), true));
        assert!(!a.observe(k(2, 0), true));
        for n in 1..8 {
            assert!(a.observe(k(1, n), false));
            assert!(a.observe(k(1, n), true));
        }
        assert!(!a.observe(k(1, 8), true));
        assert!(!a.observe(k(1, 0), true));
    }
}
