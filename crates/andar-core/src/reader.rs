use crate::{
    Key,
    cache::{Cache, Policy},
    store::{Page, Snapshot},
};
use std::{
    io::{self, Error, ErrorKind},
    panic::{self, AssertUnwindSafe},
    sync::{Condvar, Mutex},
};

#[derive(Debug, PartialEq, Eq, Clone, Copy)]
pub enum Access {
    Hit,
    Source,
    Shared,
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
struct Pool {
    state: Mutex<State>,
    changed: Condvar,
}

/// All variants reserve the same in-flight capacity, even in serial trials.
const MAX_IN_FLIGHT: usize = 16;

impl Pool {
    fn new(policy: Policy, budget: usize) -> io::Result<Self> {
        let fixed = size_of::<Reader>() + size_of::<Flight>() * MAX_IN_FLIGHT;
        let space = budget
            .checked_sub(fixed)
            .ok_or(Error::other("budget cannot hold flight buffers"))?;
        let slots = space / Cache::<Page>::PER_SLOT;
        if slots == 0 {
            return Err(Error::other("budget cannot hold a page"));
        }
        Ok(Self {
            state: Mutex::new(State {
                cache: Cache::new(policy, slots),
                flights: std::iter::repeat_with(Flight::default)
                    .take(MAX_IN_FLIGHT)
                    .collect(),
            }),
            changed: Condvar::new(),
        })
    }

    fn fetch(
        &self,
        key: Key,
        load: impl FnOnce() -> io::Result<Page>,
    ) -> io::Result<(Page, Access)> {
        let mut state = self.state.lock().unwrap();
        let (hit, admit) = state.cache.lookup(key);
        if let Some(page) = hit {
            return Ok((*page, Access::Hit));
        }
        if let Some(index) = state.flights.iter().position(|f| f.key == Some(key)) {
            state.flights[index].waiters += 1;
            while state.flights[index].result.is_none() {
                state = self.changed.wait(state).unwrap();
            }
            let flight = &mut state.flights[index];
            let result = flight.result.unwrap();
            flight.waiters -= 1;
            if flight.waiters == 0 {
                *flight = Flight::default();
            }
            return result.map(|p| (p, Access::Shared)).map_err(Error::from);
        }
        let Some(index) = state.flights.iter().position(|f| f.key.is_none()) else {
            return Err(Error::new(
                ErrorKind::WouldBlock,
                "16 reads already in flight",
            ));
        };
        state.flights[index].key = Some(key);
        drop(state);

        // Only the source runs outside the lock. Publish failure even during unwinding.
        let result = panic::catch_unwind(AssertUnwindSafe(load));
        let mut state = self.state.lock().unwrap();
        let published = match &result {
            Ok(Ok(page)) => {
                state.cache.fill(key, *page, admit);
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
    pub fn new(source: Snapshot, policy: Policy, budget: usize) -> io::Result<Self> {
        Ok(Self {
            source,
            pool: Pool::new(policy, budget)?,
        })
    }
    pub fn read(&self, key: Key) -> io::Result<(Page, Access)> {
        self.pool.fetch(key, || self.source.read(key))
    }
    /// Total inline and array bytes, excluding per-caller stack and OS allocations.
    pub fn allocation(&self) -> (usize, usize) {
        let state = self.pool.state.lock().unwrap();
        let cache = state.cache.allocated_bytes() - size_of::<Cache<Page>>();
        (
            size_of::<Self>() + size_of_val(&*state.flights) + cache,
            cache / Cache::<Page>::PER_SLOT,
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
    fn coalesces_and_releases_waiters() {
        assert!(Pool::new(Policy::Clock, 8192).is_err());
        for mode in 0..3 {
            let pool = Pool::new(Policy::Lru, 256 * 1024).unwrap();
            let key = Key::default();
            let (started, ready) = mpsc::channel();
            let (release, gate) = mpsc::channel();
            thread::scope(|s| {
                let leader = s.spawn(|| {
                    pool.fetch(key, move || {
                        started.send(()).unwrap();
                        gate.recv_timeout(Duration::from_secs(5)).unwrap();
                        match mode {
                            0 => Ok([42; 8192]),
                            1 => Err(Error::from(ErrorKind::UnexpectedEof)),
                            _ => panic!("cancelled"),
                        }
                    })
                });
                ready.recv_timeout(Duration::from_secs(5)).unwrap();
                let (done, rx) = mpsc::channel();
                let shared_pool = &pool;
                s.spawn(move || {
                    let res = shared_pool.fetch(key, || panic!("duplicate source read"));
                    done.send(res).unwrap();
                });
                let deadline = Instant::now() + Duration::from_secs(3);
                while pool.state.lock().unwrap().flights[0].waiters == 0 {
                    assert!(Instant::now() < deadline);
                    thread::yield_now();
                }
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
