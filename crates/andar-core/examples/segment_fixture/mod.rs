use andar_core::{
    Key, PAGE,
    segments::{Address, Version},
    store::Page,
};
pub const HALF: u32 = 4112;
pub const VERSION: Version = Version {
    cluster: 17,
    generation: 42,
};
pub fn address(i: u32) -> Address {
    Address {
        tablespace: 1663,
        database: 5,
        relation: 1 + i / HALF,
        fork: 0,
        block: i % HALF,
    }
}
pub fn key(i: u32) -> Key {
    Key {
        dataset: 1 + i / HALF,
        relation: 1,
        block: i % HALF,
    }
}
pub fn page(i: u32) -> Page {
    let mut data = [0; PAGE];
    for (j, chunk) in data.as_chunks_mut::<8>().0.iter_mut().enumerate() {
        let n = (u64::from(i) << 32) | j as u64;
        *chunk = n.wrapping_mul(0x9e3779b97f4a7c15).to_le_bytes();
    }
    data
}
