//! Bounded per-thread aggregates for the continuous synthetic driver.
use std::fmt::Write;

pub(super) const RATE: usize = 20_000;
pub(super) const SECOND: u64 = 1_000_000_000;
pub(super) const GAP: u64 = SECOND / RATE as u64;
pub(super) fn last_due(window: usize) -> u64 {
    (window as u64 + 1) * SECOND - GAP
}

#[derive(Clone, Default)]
pub(super) struct Window {
    first: usize,
    last: usize,
    count: usize,
    pages: usize,
    weight: u64,
    widths: [u32; 16],
    owners: [u32; 16],
    delay: [u32; 7],
    secondary: [u32; 7],
    end: u64,
    pending: u32,
    rejected: usize,
    lost: usize,
    lost_weight: u64,
    peak: u64,
}

fn bucket(ns: u64) -> usize {
    [10_000, 50_000, 100_000, 300_000, 1_000_000, 5_000_000].partition_point(|&b| b < ns)
}

impl Window {
    pub(super) fn allocate(count: usize) -> Vec<Self> {
        // Touch each window before the barrier, even on demand-zero systems.
        vec![
            Self {
                first: usize::MAX,
                ..Self::default()
            };
            count / RATE
        ]
    }
    pub(super) fn add(&mut self, i: usize, n: usize, finish: u64, delay: u64, secondary: u64) {
        if self.count == 0 {
            self.first = i;
        }
        self.last = i;
        self.count += 1;
        self.pages += n;
        self.weight += (i as u64 + 1) * n as u64;
        self.widths[n - 1] += 1;
        self.owners[i % 16] += n as u32;
        self.delay[bucket(delay)] += 1;
        self.secondary[bucket(secondary)] += 1;
        self.end = finish;
        self.pending += u32::from(finish > (i / RATE + 1) as u64 * SECOND);
    }
    pub(super) fn reservation(&mut self, used: u64, lost: usize) {
        self.peak = self.peak.max(used);
        self.rejected += usize::from(lost > 0);
        self.lost += lost;
        self.lost_weight += (self.last as u64 + 1) * lost as u64;
    }
    pub(super) fn report(windows: &[Self], id: usize, cpu: i64, cycles: i64) -> String {
        let mut out = format!("actor {id} {cpu} {cycles}\n");
        for (index, w) in windows.iter().enumerate() {
            writeln!(
                out,
                "[{}, {}, {}, {}, {}, {}, {}, {}, {}, {}, {:?}, {:?}, {:?}, {:?}, {}, {}]",
                index,
                w.first,
                w.last,
                w.count,
                w.pages,
                w.weight,
                w.end,
                w.pending,
                w.rejected,
                w.peak,
                w.widths,
                w.owners,
                w.delay,
                w.secondary,
                w.lost,
                w.lost_weight
            )
            .unwrap();
        }
        out
    }
}
