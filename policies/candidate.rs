use crate::Key;

/// Direct-mapped history bounds the cost of tracking unrelated streams.
/// A collision forgets history, never page identity.
#[derive(Default)]
pub(crate) struct Detector([Option<(Key, u32)>; 16]);
impl Detector {
    pub fn observe(&mut self, key: Key) -> (bool, bool) {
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
        let reset = slot.is_some() && count == 1;
        *slot = Some((key, count));
        (count < 8, reset)
    }
    /// A trailing bitmap. Only distinct blocks in the last width positions vote.
    pub fn window(&mut self, key: Key, width: u32, threshold: u32) -> (bool, bool) {
        let slot = &mut self.0[((key.dataset.wrapping_mul(31) ^ key.relation) % 16) as usize];
        let (high, bits, reset) = match *slot {
            Some((high, bits))
                if (high.dataset, high.relation) == (key.dataset, key.relation)
                    && high.block.abs_diff(key.block) < width =>
            {
                if key.block > high.block {
                    (key, (bits << (key.block - high.block)) | 1, false)
                } else {
                    (high, bits | (1 << (high.block - key.block)), false)
                }
            }
            _ => (key, 1, slot.is_some()),
        };
        let bits = bits & (u32::MAX >> (32 - width));
        *slot = Some((high, bits));
        (bits.count_ones() < threshold, reset)
    }
}
