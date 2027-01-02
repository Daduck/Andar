//! Single-owner replay. No database callback or shared-memory synchronization.
use super::{Completion, Outcome, Reply, Request, address, answer, disposition, primary, queued};
use andar_core::{
    PAGE,
    segments::{self, Snapshot, Version},
};
use std::{io, path::Path, time::Instant};

#[derive(Clone, Copy, Eq, PartialEq)]
struct Key {
    request: Request,
    handle_generation: u64,
}

struct Pending {
    key: Key,
    copied: Option<usize>,
    terminal: Option<usize>,
}

struct Slot {
    pending: Option<Pending>,
    bytes: Box<[u8]>,
}

struct Pool {
    slots: [Slot; 2],
    session: u64,
    last: u64,
    peak: usize,
    refused: usize,
    copied: usize,
    lost: usize,
    matched: usize,
}

enum Event<'a> {
    Prefix(Completion, &'a [u8]),
    Terminal(Option<usize>),
    Response(Reply),
    Expired,
}

impl Pool {
    fn new(session: u64) -> Self {
        Self {
            slots: std::array::from_fn(|_| Slot {
                pending: None,
                bytes: vec![0; 16 * PAGE].into_boxed_slice(),
            }),
            session,
            last: 0,
            peak: 0,
            refused: 0,
            copied: 0,
            lost: 0,
            matched: 0,
        }
    }

    fn reserve(&mut self, key: Key) -> bool {
        let r = key.request;
        if r.session != self.session || r.seq <= self.last {
            return false;
        }
        // A refused sequence number must never be reused.
        self.last = r.seq;
        if !(1..=16).contains(&r.pages) || r.address.block.checked_add(r.pages as u32 - 1).is_none()
        {
            return false;
        }
        let Some(slot) = self.slots.iter_mut().find(|s| s.pending.is_none()) else {
            self.refused += 1;
            return false;
        };
        slot.pending = Some(Pending {
            key,
            copied: None,
            terminal: None,
        });
        self.peak = self
            .peak
            .max(self.slots.iter().filter(|s| s.pending.is_some()).count());
        true
    }

    fn reconnect(&mut self, session: u64) {
        assert!(session > self.session);
        for slot in &mut self.slots {
            self.lost += usize::from(slot.pending.take().is_some());
        }
        self.session = session;
        self.last = 0;
    }

    // Only the consumer's response branch runs the allocating reader checks.
    fn event(
        &mut self,
        key: Key,
        event: Event<'_>,
        root: &Path,
        deadline: Instant,
    ) -> Option<Outcome> {
        let Some(slot) = self
            .slots
            .iter_mut()
            .find(|s| s.pending.as_ref().is_some_and(|p| p.key == key))
        else {
            return Some(Outcome::WrongRequest);
        };
        let p = slot.pending.as_mut().unwrap();
        let r = key.request;
        let result = match event {
            Event::Prefix(Completion::Verified(n), source)
                if p.copied.is_none()
                    && (1..=r.pages).contains(&n)
                    && source.len() == r.pages * PAGE
                    && p.terminal.is_none_or(|count| count == n) =>
            {
                slot.bytes[..n * PAGE].copy_from_slice(&source[..n * PAGE]);
                self.copied += n;
                p.copied = Some(n);
                return None;
            }
            Event::Terminal(Some(n))
                if p.terminal.is_none()
                    && (1..=r.pages).contains(&n)
                    && p.copied.is_none_or(|count| count == n) =>
            {
                p.terminal = Some(n);
                return None;
            }
            Event::Response(reply) if p.copied.is_some() && p.copied == p.terminal => {
                let pages = p.copied.unwrap();
                disposition(
                    root,
                    Request { pages, ..r },
                    Some(&slot.bytes[..pages * PAGE]),
                    queued(reply),
                    deadline,
                )
            }
            Event::Expired => Outcome::Timeout,
            Event::Terminal(None) => Outcome::Failed,
            _ => Outcome::Ineligible,
        };
        slot.pending = None;
        if let Outcome::Matched(n) = result {
            self.matched += n;
        } else {
            self.lost += 1;
        }
        Some(result)
    }
}

pub(super) fn exercise(
    root: &Path,
    snapshot: &Snapshot,
    base: Request,
    deadline: Instant,
) -> io::Result<()> {
    use Event::*;
    use Outcome::*;
    let mut pool = Pool::new(base.session);
    let send = |pool: &mut Pool, key, event: Event<'_>| pool.event(key, event, root, deadline);
    let key = |seq, block, pages| Key {
        request: Request {
            seq,
            address: address(block),
            pages,
            ..base
        },
        handle_generation: 7,
    };
    let copy = |pool: &mut Pool, k: Key, n| {
        let r = k.request;
        let mut source = primary(r.address.block, r.pages);
        assert_eq!(
            send(pool, k, Prefix(Completion::Verified(n), &source)),
            None
        );
        source.fill(255);
        assert!(source.iter().all(|&b| b == 255));
    };
    let end = |pool: &mut Pool, k, n| assert_eq!(send(pool, k, Terminal(Some(n))), None);
    let response = |k: Key, n| {
        Response(answer(
            snapshot,
            Request {
                pages: n,
                ..k.request
            },
        ))
    };

    let slow = key(1, 24, 16);
    let short = key(2, 31, 4);
    let refused = key(3, 33, 2);
    assert!(pool.reserve(slow));
    copy(&mut pool, slow, 16);
    assert!(pool.reserve(short));
    end(&mut pool, short, 2);
    copy(&mut pool, short, 2);
    assert!(!pool.reserve(refused));
    assert_eq!(pool.copied, 18);
    assert_eq!(send(&mut pool, short, response(short, 2)), Some(Matched(2)));
    assert!(!pool.reserve(refused));
    let tail = key(4, 33, 2);
    assert!(pool.reserve(tail));
    copy(&mut pool, tail, 2);
    end(&mut pool, tail, 2);
    for stale in [
        short,
        Key {
            handle_generation: 6,
            ..tail
        },
        key(4, 34, 2),
        key(4, 33, 1),
    ] {
        assert_eq!(
            send(&mut pool, stale, response(stale, 2)),
            Some(WrongRequest)
        );
    }
    assert_eq!(send(&mut pool, tail, response(tail, 2)), Some(Matched(2)));
    assert_eq!(send(&mut pool, slow, Expired), Some(Timeout));
    assert_eq!(
        send(&mut pool, slow, response(slow, 16)),
        Some(WrongRequest)
    );

    // Reject invalid events in both orders. Count no conflicting copy as a match.
    let bad = key(5, 31, 4);
    assert!(pool.reserve(bad));
    end(&mut pool, bad, 2);
    assert_eq!(
        send(
            &mut pool,
            bad,
            Prefix(Completion::Verified(4), &primary(31, 4))
        ),
        Some(Ineligible)
    );
    let bad = key(6, 31, 4);
    assert!(pool.reserve(bad));
    copy(&mut pool, bad, 2);
    assert_eq!(send(&mut pool, bad, Terminal(Some(4))), Some(Ineligible));
    let duplicate = key(7, 31, 4);
    assert!(pool.reserve(duplicate));
    end(&mut pool, duplicate, 2);
    assert_eq!(
        send(&mut pool, duplicate, Terminal(Some(2))),
        Some(Ineligible)
    );
    for (seq, event, expected) in [
        (8, Terminal(None), Failed),
        (
            9,
            Prefix(Completion::Unverified, &primary(31, 4)),
            Ineligible,
        ),
        (10, response(short, 2), Ineligible),
    ] {
        let bad = key(seq, 31, 4);
        assert!(pool.reserve(bad));
        assert_eq!(send(&mut pool, bad, event), Some(expected));
    }
    let interrupted = key(11, 31, 4);
    assert!(pool.reserve(interrupted));
    copy(&mut pool, interrupted, 4);
    pool.reconnect(2);
    assert!(!pool.reserve(interrupted));
    let fresh = |seq| Key {
        request: Request {
            session: 2,
            seq,
            ..base
        },
        handle_generation: 8,
    };
    let k = fresh(11);
    assert!(pool.reserve(k));
    copy(&mut pool, k, 4);
    end(&mut pool, k, 4);
    assert_eq!(
        send(&mut pool, interrupted, response(interrupted, 4)),
        Some(WrongRequest)
    );
    let mut changed = answer(snapshot, k.request);
    changed.1.as_mut().unwrap()[PAGE] ^= 1;
    assert_eq!(send(&mut pool, k, Response(changed)), Some(Mismatch));

    let duplicate = fresh(12);
    assert!(pool.reserve(duplicate));
    copy(&mut pool, duplicate, 4);
    assert_eq!(
        send(
            &mut pool,
            duplicate,
            Prefix(Completion::Verified(4), &primary(31, 4))
        ),
        Some(Ineligible)
    );
    let full = Key {
        request: Request {
            session: 2,
            seq: 13,
            ..slow.request
        },
        handle_generation: 9,
    };
    assert!(pool.reserve(full));
    copy(&mut pool, full, 16);
    end(&mut pool, full, 16);
    assert_eq!(send(&mut pool, full, response(full, 16)), Some(Matched(16)));

    let rollback = fresh(14);
    let missing = fresh(15);
    for k in [rollback, missing] {
        assert!(pool.reserve(k));
        copy(&mut pool, k, 4);
        end(&mut pool, k, 4);
    }
    let old = base.publication;
    let changed = segments::publish(
        root,
        Version {
            generation: 2,
            ..old.version
        },
        Some(old),
    )?;
    let restored = segments::publish(root, old.version, Some(changed))?;
    assert_ne!(restored, old);
    assert_eq!(
        send(&mut pool, rollback, response(rollback, 4)),
        Some(Changed)
    );
    std::fs::remove_file(root.join("CURRENT"))?;
    assert_eq!(
        send(&mut pool, missing, response(missing, 4)),
        Some(Unknown)
    );
    assert!(pool.slots.iter().all(|slot| slot.pending.is_none()));
    assert_eq!(
        (
            pool.peak,
            pool.refused,
            pool.copied,
            pool.lost,
            pool.matched
        ),
        (2, 1, 58, 12, 20)
    );
    println!(
        "reserved_peak_bytes={} refused_ranges={} copied_pages={} lost_ranges={} matched_pages={} pending=0",
        pool.peak * 16 * PAGE,
        pool.refused,
        pool.copied,
        pool.lost,
        pool.matched
    );
    Ok(())
}
