use crate::{
    Key,
    cache::{Cache, Policy},
    store::{Page, Snapshot},
};
use std::{
    io::{self, Error, ErrorKind},
    panic::{self, AssertUnwindSafe},
    sync::{
        Condvar, Mutex,
        atomic::{AtomicU64, Ordering},
    },
    time::Instant,
};

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
pub enum Access {
    Hit,
    Source,
    Shared,
}

/// Diagnostic storage belongs to the evaluator, outside the cache budget.
/// Use one timeline for all callers during an observed trial.
#[derive(Default)]
pub struct Timeline {
    order: AtomicU64,
    leaders: [AtomicU64; MAX_IN_FLIGHT],
}

impl Timeline {
    pub fn tick(&self) -> u64 {
        self.order.fetch_add(1, Ordering::Relaxed) + 1
    }
}

/// Zero is reserved for absent transitions. A flight is identified by its
/// leader's lookup sequence, even if the same slot is reused later.
#[derive(Default, Debug)]
pub struct Observation {
    pub lookup: u64,
    pub flight: u64,
    pub io_done: u64,
    pub publish: u64,
    pub admit: bool,
    pub filled: bool,
    pub failed: bool,
    pub wait_ns: u64,
    pub held_ns: u64,
    pub sleep_ns: u64,
    pub wakes: u32,
    pub copies: u32,
}

struct Probe<'a> {
    clock: &'a Timeline,
    row: &'a mut Observation,
    since: Instant,
}
impl Probe<'_> {
    fn elapsed(&mut self) -> u64 {
        let now = Instant::now();
        let delta = now.duration_since(self.since);
        self.since = now;
        delta.as_nanos() as u64
    }
    fn release(&mut self) {
        self.row.held_ns += self.elapsed();
    }
}

#[derive(Default)]
struct Flight {
    key: Option<Key>,
    waiters: usize,
    result: Option<Result<Page, ErrorKind>>,
}

struct State {
    cache: Cache<Page>,
    flights: Box<[Flight]>,
}
pub(crate) struct Pool {
    state: Mutex<State>,
    changed: Condvar,
}

/// All variants reserve the same in-flight capacity, even in serial trials.
const MAX_IN_FLIGHT: usize = 16;

impl Pool {
    fn new(policy: Policy, budget: usize) -> io::Result<Self> {
        let (_, slots) = Reader::capacity_for(policy, budget)?;
        Ok(Self::with_slots(policy, slots))
    }

    pub(crate) fn extra_bytes(slots: usize) -> usize {
        slots * Cache::<Page>::PER_SLOT + size_of::<Flight>() * MAX_IN_FLIGHT
    }

    #[cfg(test)]
    pub(crate) fn waiting(&self, key: Key) -> usize {
        self.state
            .lock()
            .unwrap()
            .flights
            .iter()
            .find(|f| f.key == Some(key))
            .map_or(0, |f| f.waiters)
    }

    pub(crate) fn overlap(&self, disk: &Cache<()>) -> usize {
        self.state
            .lock()
            .unwrap()
            .cache
            .keys()
            .filter(|&k| disk.find(k).is_some())
            .count()
    }

    pub(crate) fn with_slots(policy: Policy, slots: usize) -> Self {
        Self {
            state: Mutex::new(State {
                cache: Cache::new(policy, slots),
                flights: std::iter::repeat_with(Flight::default)
                    .take(MAX_IN_FLIGHT)
                    .collect(),
            }),
            changed: Condvar::new(),
        }
    }

    fn fetch(
        &self,
        key: Key,
        load: impl FnOnce() -> io::Result<Page>,
    ) -> io::Result<(Page, Access)> {
        self.fetch_inner::<false>(key, load, None)
    }

    #[inline(always)]
    fn fetch_inner<const SHORT: bool>(
        &self,
        key: Key,
        load: impl FnOnce() -> io::Result<Page>,
        probe: Option<Probe<'_>>,
    ) -> io::Result<(Page, Access)> {
        self.fetch_until::<SHORT>(key, load, probe, None, true)
    }

    pub(crate) fn bounded(
        &self,
        key: Key,
        load: impl FnOnce() -> io::Result<Page>,
        deadline: Instant,
        allow_fill: bool,
    ) -> io::Result<(Page, Access)> {
        if Instant::now() >= deadline {
            return Err(ErrorKind::TimedOut.into());
        }
        let result = self.fetch_until::<false>(key, load, None, Some(deadline), allow_fill);
        if Instant::now() >= deadline {
            return Err(ErrorKind::TimedOut.into());
        }
        result
    }

    #[inline(always)]
    fn fetch_until<const SHORT: bool>(
        &self,
        key: Key,
        load: impl FnOnce() -> io::Result<Page>,
        mut probe: Option<Probe<'_>>,
        deadline: Option<Instant>,
        allow_fill: bool,
    ) -> io::Result<(Page, Access)> {
        let mut state = self.state.lock().unwrap();
        if let Some(t) = &mut probe {
            t.row.wait_ns = t.elapsed();
            t.row.lookup = t.clock.tick();
        }
        let (hit, admit) = state.cache.lookup(key);
        let admit = admit && allow_fill;
        if let Some(t) = &mut probe {
            t.row.admit = admit;
        }
        if let Some(page) = hit {
            let result = (*page, Access::Hit);
            if let Some(t) = &mut probe {
                t.row.copies += 1;
                t.release();
            }
            return Ok(result);
        }
        if let Some(index) = state.flights.iter().position(|f| f.key == Some(key)) {
            state.flights[index].waiters += 1;
            if let Some(t) = &mut probe {
                t.row.flight = t.clock.leaders[index].load(Ordering::Relaxed);
            }
            while state.flights[index].result.is_none() {
                if let Some(t) = &mut probe {
                    t.release();
                }
                state = if let Some(end) = deadline {
                    let Some(remaining) = end.checked_duration_since(Instant::now()) else {
                        state.flights[index].waiters -= 1;
                        return Err(ErrorKind::TimedOut.into());
                    };
                    self.changed.wait_timeout(state, remaining).unwrap().0
                } else {
                    self.changed.wait(state).unwrap()
                };
                if let Some(t) = &mut probe {
                    t.row.sleep_ns += t.elapsed();
                    t.row.wakes += 1;
                }
            }
            let flight = &mut state.flights[index];
            let result = flight.result.unwrap();
            flight.waiters -= 1;
            if flight.waiters == 0 {
                *flight = Flight::default();
            }
            if let Some(t) = &mut probe {
                t.row.failed = result.is_err();
                t.row.copies += u32::from(result.is_ok());
                t.release();
            }
            return result.map(|p| (p, Access::Shared)).map_err(Error::from);
        }
        let Some(index) = state.flights.iter().position(|f| f.key.is_none()) else {
            if let Some(t) = &mut probe {
                t.row.failed = true;
                t.release();
            }
            return Err(Error::new(
                ErrorKind::WouldBlock,
                "16 reads already in flight",
            ));
        };
        state.flights[index].key = Some(key);
        if let Some(t) = &mut probe {
            t.row.flight = t.row.lookup;
            t.clock.leaders[index].store(t.row.lookup, Ordering::Relaxed);
            t.release();
        }
        drop(state);

        // Only the source runs outside the lock. Publish failure even during unwinding.
        let result = panic::catch_unwind(AssertUnwindSafe(load));
        if let Some(t) = &mut probe {
            t.row.io_done = t.clock.tick();
            t.since = Instant::now();
        }
        let mut state = self.state.lock().unwrap();
        if let Some(t) = &mut probe {
            t.row.wait_ns += t.elapsed();
            t.row.publish = t.clock.tick();
        }
        // No follower can join between this check and retiring the key.
        // Leave the empty result in place instead of replacing the entire flight.
        if SHORT && state.flights[index].waiters == 0 {
            debug_assert!(state.flights[index].result.is_none());
            if let Ok(Ok(page)) = &result {
                let filled = state.cache.fill(key, *page, admit);
                if let Some(t) = &mut probe {
                    t.row.filled = filled;
                    t.row.copies += u32::from(filled);
                }
            }
            state.flights[index].key = None;
            if let Some(t) = &mut probe {
                t.row.failed = !matches!(result, Ok(Ok(_)));
                t.release();
            }
        } else {
            let published = match &result {
                Ok(Ok(page)) => {
                    let filled = state.cache.fill(key, *page, admit);
                    if let Some(t) = &mut probe {
                        t.row.filled = filled;
                        t.row.copies += u32::from(filled);
                    }
                    Ok(*page)
                }
                Ok(Err(err)) => Err(err.kind()),
                Err(_) => Err(ErrorKind::Interrupted),
            };
            let flight = &mut state.flights[index];
            if flight.waiters == 0 {
                *flight = Flight::default();
            } else {
                flight.result = Some(published);
                if let Some(t) = &mut probe {
                    t.row.copies += u32::from(published.is_ok());
                }
            }
            if let Some(t) = &mut probe {
                t.row.failed = published.is_err();
                t.release();
            }
        }
        drop(state);
        self.changed.notify_all();
        match result {
            Ok(value) => value.map(|p| (p, Access::Source)),
            Err(payload) => panic::resume_unwind(payload),
        }
    }
}

pub struct Reader {
    source: Snapshot,
    pool: Pool,
}
impl Reader {
    /// Nested sizes for platform diagnostics. These values are not additive.
    pub fn layout_sizes() -> [(&'static str, usize); 9] {
        [
            ("reader", size_of::<Self>()),
            ("snapshot", size_of::<Snapshot>()),
            ("pool", size_of::<Pool>()),
            ("locked_state", size_of::<Mutex<State>>()),
            ("state", size_of::<State>()),
            ("condvar", size_of::<Condvar>()),
            ("cache", size_of::<Cache<Page>>()),
            ("flight", size_of::<Flight>()),
            ("per_slot", Cache::<Page>::PER_SLOT),
        ]
    }

    /// Effective allocation and usable slots including the fixed flight pool.
    pub fn capacity(budget: usize) -> io::Result<(usize, usize)> {
        Self::capacity_for(Policy::Lru, budget)
    }
    pub fn capacity_for(policy: Policy, budget: usize) -> io::Result<(usize, usize)> {
        let fixed =
            size_of::<Reader>() + size_of::<Flight>() * MAX_IN_FLIGHT + policy.history_bytes();
        let space = budget
            .checked_sub(fixed)
            .ok_or(Error::other("budget cannot hold flight buffers"))?;
        let slots = space / Cache::<Page>::PER_SLOT;
        if slots == 0 {
            return Err(Error::other("budget cannot hold a page"));
        }
        Ok((fixed + slots * Cache::<Page>::PER_SLOT, slots))
    }

    pub fn new(source: Snapshot, policy: Policy, budget: usize) -> io::Result<Self> {
        Ok(Self {
            source,
            pool: Pool::new(policy, budget)?,
        })
    }
    pub fn read(&self, key: Key) -> io::Result<(Page, Access)> {
        self.pool.fetch(key, || self.source.read(key))
    }
    /// Experimental publication path. Uses the same arena and flight reservations.
    pub fn read_short(&self, key: Key) -> io::Result<(Page, Access)> {
        self.pool
            .fetch_inner::<true>(key, || self.source.read(key), None)
    }
    pub fn read_observed(
        &self,
        key: Key,
        clock: &Timeline,
        row: &mut Observation,
    ) -> io::Result<(Page, Access)> {
        self.observe::<false>(key, clock, row)
    }
    pub fn observe<const SHORT: bool>(
        &self,
        key: Key,
        clock: &Timeline,
        row: &mut Observation,
    ) -> io::Result<(Page, Access)> {
        *row = Observation::default();
        self.pool.fetch_inner::<SHORT>(
            key,
            || self.source.read(key),
            Some(Probe {
                clock,
                row,
                since: Instant::now(),
            }),
        )
    }
    /// Total inline and array bytes, excluding per-caller stack and OS allocations.
    pub fn allocation(&self) -> (usize, usize) {
        let state = self.pool.state.lock().unwrap();
        let cache = state.cache.allocated_bytes() - size_of::<Cache<Page>>();
        (
            size_of::<Self>() + size_of_val(&*state.flights) + cache,
            state.cache.capacity(),
        )
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{
        sync::mpsc,
        thread,
        time::{Duration, Instant},
    };

    #[test]
    fn nonresident_tags_reduce_capacity() {
        for mib in [16, 24, 32] {
            let budget = mib << 20;
            let (total, slots) = Reader::capacity(budget).unwrap();
            for name in ["ghost-1024-2", "feedback-4096-4", "second-16384-0"] {
                let p = Policy::named(name).unwrap();
                let (charged, n) = Reader::capacity_for(p, budget).unwrap();
                assert!(charged <= budget && n < slots);
                assert_eq!(
                    charged,
                    total + p.history_bytes() - (slots - n) * Cache::<Page>::PER_SLOT
                );
                assert!(Reader::capacity_for(p, p.history_bytes()).is_err());
            }
        }
    }
    #[test]
    fn coalesces_and_releases_waiters() {
        exercise::<false>();
        exercise::<true>();
    }

    fn exercise<const SHORT: bool>() {
        let pool = Pool::new(Policy::Lru, 256 * 1024).unwrap();
        let k = Key::default();
        for _ in 0..32 {
            assert!(
                pool.fetch_inner::<SHORT>(k, || Err(ErrorKind::Interrupted.into()), None)
                    .is_err()
            );
        }
        let mut state = pool.state.lock().unwrap();
        for (i, f) in state.flights.iter_mut().enumerate() {
            assert!(f.key.is_none() && f.result.is_none());
            f.key = Some(Key {
                block: i as u32 + 1,
                ..k
            });
        }
        drop(state);
        assert_eq!(
            pool.fetch_inner::<SHORT>(k, || panic!("overcommitted"), None)
                .unwrap_err()
                .kind(),
            ErrorKind::WouldBlock
        );
        pool.state.lock().unwrap().flights[0].key = None;
        for i in 0..256 {
            let key = Key { block: i + 17, ..k };
            let page = [i as u8; 8192];
            assert_eq!(
                pool.fetch_inner::<SHORT>(key, || Ok(page), None).unwrap(),
                (page, Access::Source)
            );
            assert_eq!(
                pool.fetch_inner::<SHORT>(key, || panic!("lost fill"), None)
                    .unwrap(),
                (page, Access::Hit)
            );
        }
        assert!(Pool::new(Policy::Clock, 8192).is_err());
        for mode in 0..3 {
            let pool = Pool::new(Policy::Lru, 256 * 1024).unwrap();
            let key = Key::default();
            let clock = Timeline::default();
            let mut observed = Observation::default();
            let (started, ready) = mpsc::channel();
            let (release, gate) = mpsc::channel();
            thread::scope(|s| {
                let leader = s.spawn(|| {
                    pool.fetch_inner::<SHORT>(
                        key,
                        move || {
                            started.send(()).unwrap();
                            gate.recv_timeout(Duration::from_secs(5)).unwrap();
                            match mode {
                                0 => Ok([42; 8192]),
                                1 => Err(Error::from(ErrorKind::UnexpectedEof)),
                                _ => panic!("cancelled"),
                            }
                        },
                        Some(Probe {
                            clock: &clock,
                            row: &mut observed,
                            since: Instant::now(),
                        }),
                    )
                });
                ready.recv_timeout(Duration::from_secs(5)).unwrap();
                let (done, rx) = mpsc::channel();
                let shared_pool = &pool;
                let timeline = &clock;
                s.spawn(move || {
                    let mut row = Observation::default();
                    let res = shared_pool.fetch_inner::<SHORT>(
                        key,
                        || panic!("duplicate source read"),
                        Some(Probe {
                            clock: timeline,
                            row: &mut row,
                            since: Instant::now(),
                        }),
                    );
                    assert_eq!(row.flight, 1);
                    assert!(row.wakes >= 1);
                    assert_eq!(row.failed, mode != 0);
                    done.send(res).unwrap();
                });
                let deadline = Instant::now() + Duration::from_secs(3);
                while pool.state.lock().unwrap().flights[0].waiters == 0 {
                    assert!(Instant::now() < deadline);
                    thread::yield_now();
                }
                // A timed-out second follower must not cancel the first.
                let short = Instant::now() + Duration::from_millis(2);
                assert_eq!(
                    pool.bounded(key, || panic!("duplicate"), short, false)
                        .unwrap_err()
                        .kind(),
                    ErrorKind::TimedOut
                );
                assert_eq!(pool.state.lock().unwrap().flights[0].waiters, 1);
                // A distinct key must still make progress while the leader is blocked.
                pool.fetch(Key { block: 1, ..key }, || Ok([2; 8192]))
                    .unwrap();
                release.send(()).unwrap();
                let shared = rx.recv_timeout(Duration::from_secs(5)).unwrap();
                match mode {
                    0 => assert_eq!(shared.unwrap(), ([42; 8192], Access::Shared)),
                    1 => assert_eq!(shared.unwrap_err().kind(), ErrorKind::UnexpectedEof),
                    _ => assert_eq!(shared.unwrap_err().kind(), ErrorKind::Interrupted),
                }
                assert_eq!(leader.join().is_err(), mode == 2);
            });
            assert_eq!(observed.failed, mode != 0);
            assert_eq!(observed.filled, mode == 0);
            assert!(observed.publish > observed.io_done && observed.io_done > observed.lookup);
            let (_, access) = pool.fetch(key, || Ok([1; 8192])).unwrap();
            assert_eq!(
                access,
                if mode == 0 {
                    Access::Hit
                } else {
                    Access::Source
                }
            );
        }
    }
}
