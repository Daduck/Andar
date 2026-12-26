use crate::Key;

/// Direct-mapped history bounds the cost of tracking unrelated streams.
/// A collision forgets history, never page identity.
#[derive(Default)]
pub(crate) struct Detector([Option<(Key, u8)>; 16]);
impl Detector {
    pub fn admit(&mut self, key: Key) -> bool {
        let slot = &mut self.0[((key.dataset.wrapping_mul(31) ^ key.relation) % 16) as usize];
        let count = match *slot {
            Some((last, n))
                if (last.dataset, last.relation, last.block.checked_add(1))
                    == (key.dataset, key.relation, Some(key.block)) =>
            {
                n.saturating_add(1)
            }
            _ => 1,
        };
        *slot = Some((key, count));
        count < 8
    }
}
