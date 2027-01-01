#![forbid(unsafe_code)]

pub const PAGE: usize = 8192;

#[derive(Clone, Copy, Debug, Default, PartialEq, Eq, Hash)]
pub struct Key {
    pub dataset: u32,
    pub relation: u32,
    pub block: u32,
}
pub mod cache;
#[path = "../../../policies/candidate.rs"]
mod candidate;
pub mod reader;
pub mod reuse;
pub mod segments;
pub mod store;
pub mod tier;
