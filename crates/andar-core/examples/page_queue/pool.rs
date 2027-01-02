//! Offline replay. Reservations own their pages until the last consumer drops them.
use andar_core::{PAGE, segments::Address};
use std::sync::{
    Mutex,
    atomic::{AtomicBool, AtomicU64, AtomicUsize, Ordering::SeqCst},
};

pub const WIDTH: usize = 16;
const FAILED: u64 = 17;
const CANCEL: u64 = 18;
const INVALID: u64 = 19;
static NEXT: AtomicU64 = AtomicU64::new(1);

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Key {
    pub session: u64,
    pub seq: u64,
    pub handle_generation: u64,
    pub epoch: u64,
    pub address: Address,
    pub pages: usize,
}

#[derive(Clone, Copy)]
pub struct Ticket {
    key: Key,
    head: usize,
    // Low byte is the terminal count or a failure. Never recycle the high bits.
    stamp: u64,
}

struct Page {
    taken: AtomicBool,
    state: AtomicU64,
    bytes: Mutex<[u8; PAGE]>,
}

pub struct Pool {
    pages: Vec<Page>,
    fixed: bool,
    occupied: AtomicUsize,
    peak: AtomicUsize,
    pub epoch: AtomicU64,
}

#[derive(Debug, Eq, PartialEq)]
pub enum Reject {
    Full,
    Invalid,
    Cancelled,
    Failed,
    Incomplete,
    Wrong,
    Mismatch,
    Changed,
}

pub struct Lease<'a> {
    pool: &'a Pool,
    ticket: Ticket,
    indices: [u16; WIDTH],
    count: usize,
    copied: usize,
}

#[derive(Default)]
pub struct Scan {
    pub probes: usize,
    pub failed: usize,
    pub skipped: usize,
}

impl Pool {
    pub fn new(pages: usize, fixed: bool) -> Self {
        assert!(matches!(pages, 32 | 128 | 512 | 2048));
        Self {
            pages: (0..pages)
                .map(|_| Page {
                    taken: AtomicBool::new(false),
                    state: AtomicU64::new(0),
                    bytes: Mutex::new([0; PAGE]),
                })
                .collect(),
            occupied: AtomicUsize::new(0),
            peak: AtomicUsize::new(0),
            epoch: AtomicU64::new(1),
            fixed,
        }
    }

    pub fn reserve(&self, key: Key) -> Result<Lease<'_>, Reject> {
        self.scanned(key, false, &mut Scan::default())
    }

    pub fn scanned(&self, key: Key, precheck: bool, scan: &mut Scan) -> Result<Lease<'_>, Reject> {
        if !(1..=WIDTH).contains(&key.pages)
            || key
                .address
                .block
                .checked_add(key.pages as u32 - 1)
                .is_none()
        {
            return Err(Reject::Invalid);
        }
        if key.epoch == 0 || key.epoch != self.epoch.load(SeqCst) {
            return Err(Reject::Changed);
        }
        let id = NEXT.fetch_add(1, SeqCst);
        assert!(id < 1 << 56);
        let count = if self.fixed { WIDTH } else { key.pages };
        let mut indices = [0u16; WIDTH];
        let mut found = 0;
        // A bounded scan may refuse a racing offer. No waiting for capacity.
        for j in 0..self.pages.len() {
            let i = (id as usize * WIDTH + j) % self.pages.len();
            scan.probes += 1;
            if precheck
                && self.pages[i]
                    .taken
                    .load(std::sync::atomic::Ordering::Relaxed)
            {
                scan.skipped += 1;
                continue;
            }
            if self.pages[i]
                .taken
                .compare_exchange(false, true, SeqCst, SeqCst)
                .is_ok()
            {
                indices[found] = i as u16;
                found += 1;
                if found == count {
                    break;
                }
            } else {
                scan.failed += 1;
            }
        }
        if found != count {
            self.free(&indices[..found]);
            return Err(Reject::Full);
        }
        let ticket = Ticket {
            key,
            head: indices[0] as usize,
            stamp: id << 8,
        };
        self.pages[ticket.head].state.store(ticket.stamp, SeqCst);
        let n = self.occupied.fetch_add(count, SeqCst) + count;
        self.peak.fetch_max(n, SeqCst);
        Ok(Lease {
            pool: self,
            ticket,
            indices,
            count,
            copied: 0,
        })
    }

    fn free(&self, indices: &[u16]) {
        for &i in indices {
            assert!(self.pages[i as usize].taken.swap(false, SeqCst));
        }
    }

    pub fn terminal(&self, t: Ticket, key: Key, done: Option<usize>) -> bool {
        if key != t.key {
            return false;
        }
        let code = match done {
            Some(n) if (1..=key.pages).contains(&n) => n as u64,
            Some(_) => INVALID,
            None => FAILED,
        };
        let Some(page) = self.pages.get(t.head) else {
            return false;
        };
        let state = &page.state;
        match state.compare_exchange(t.stamp, t.stamp | code, SeqCst, SeqCst) {
            Ok(_) => true,
            Err(old) => {
                // A duplicate while pending invalidates the outcome. Never touch a newer owner.
                if old >> 8 == t.stamp >> 8 && old & 255 <= WIDTH as u64 {
                    let _ = state.compare_exchange(old, t.stamp | INVALID, SeqCst, SeqCst);
                }
                false
            }
        }
    }

    pub fn cancel(&self, t: Ticket) -> bool {
        let Some(page) = self.pages.get(t.head) else {
            return false;
        };
        let state = &page.state;
        // At most one competing transition from pending to a valid terminal count.
        for _ in 0..2 {
            let old = state.load(SeqCst);
            if old >> 8 != t.stamp >> 8 || old & 255 > WIDTH as u64 {
                return false;
            }
            if state
                .compare_exchange(old, t.stamp | CANCEL, SeqCst, SeqCst)
                .is_ok()
            {
                return true;
            }
        }
        false
    }

    pub fn peak(&self) -> usize {
        self.peak.load(SeqCst)
    }
    pub fn used(&self) -> usize {
        self.occupied.load(SeqCst)
    }
    pub fn metadata(&self) -> usize {
        size_of::<Self>() + self.pages.capacity() * (size_of::<Page>() - PAGE)
    }
    pub fn drained(&self) {
        assert_eq!(self.used(), 0);
        assert!(
            self.pages
                .iter()
                .all(|p| !p.taken.load(SeqCst) && p.state.load(SeqCst) == 0)
        );
        assert!(self.peak() <= self.pages.len());
    }
}

impl Lease<'_> {
    pub fn ticket(&self) -> Ticket {
        self.ticket
    }
    pub fn key(&self) -> Key {
        self.ticket.key
    }
    fn state(&self) -> &AtomicU64 {
        &self.pool.pages[self.ticket.head].state
    }
    fn valid(&self) -> Result<(), Reject> {
        match self.state().load(SeqCst) & 255 {
            CANCEL => Err(Reject::Cancelled),
            FAILED => Err(Reject::Failed),
            INVALID => Err(Reject::Invalid),
            _ => Ok(()),
        }
    }

    // Consume on every error so stale or partially copied bytes cannot be submitted.
    pub fn copy(
        mut self,
        verified: Option<usize>,
        src: &[u8],
        mut after_page: impl FnMut(usize),
    ) -> Result<Self, Reject> {
        self.valid()?;
        let n = verified.ok_or(Reject::Invalid)?;
        if self.copied != 0
            || !(1..=self.key().pages).contains(&n)
            || src.len() != self.key().pages * PAGE
        {
            return Err(Reject::Invalid);
        }
        for (i, page) in src.as_chunks::<PAGE>().0.iter().take(n).enumerate() {
            self.valid()?;
            self.pool.pages[self.indices[i] as usize]
                .bytes
                .try_lock()
                .expect("exclusive lease")
                .copy_from_slice(page);
            self.copied += 1;
            after_page(self.copied);
        }
        self.valid()?;
        Ok(self)
    }

    pub fn compare(self, reply: Key, bytes: &[u8]) -> Result<usize, Reject> {
        if reply != self.key() {
            return Err(Reject::Wrong);
        }
        self.valid()?;
        if self.copied == 0 || bytes.len() != self.copied * PAGE {
            return Err(Reject::Incomplete);
        }
        for (i, page) in bytes.as_chunks::<PAGE>().0.iter().enumerate() {
            if *self.pool.pages[self.indices[i] as usize]
                .bytes
                .try_lock()
                .expect("exclusive lease")
                != *page
            {
                return Err(Reject::Mismatch);
            }
        }
        // Seal the result against cancellation. The final epoch load fences the reply.
        let expected = self.ticket.stamp | self.copied as u64;
        if let Err(state) = self.state().compare_exchange(expected, 0, SeqCst, SeqCst) {
            return Err(match state & 255 {
                CANCEL => Reject::Cancelled,
                FAILED => Reject::Failed,
                INVALID => Reject::Invalid,
                _ => Reject::Incomplete,
            });
        }
        if self.pool.epoch.load(SeqCst) != reply.epoch {
            return Err(Reject::Changed);
        }
        Ok(self.copied)
    }
}

impl Drop for Lease<'_> {
    fn drop(&mut self) {
        self.state().store(0, SeqCst);
        self.pool.occupied.fetch_sub(self.count, SeqCst);
        self.pool.free(&self.indices[..self.count]);
    }
}
