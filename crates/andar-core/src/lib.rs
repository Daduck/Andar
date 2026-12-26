#![forbid(unsafe_code)]

pub const PAGE: usize = 8192;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct Key {
    pub dataset: u32,
    pub relation: u32,
    pub block: u32,
}
