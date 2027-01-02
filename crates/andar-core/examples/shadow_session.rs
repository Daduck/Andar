//! Offline ANDARP02 exercise. The primary buffer is borrowed, never replaced.
#[path = "shadow_session/slots.rs"]
mod slots;

use andar_core::{
    PAGE,
    segments::{self, Address, Publication, Snapshot, Version},
};
use std::{
    fs, io,
    path::Path,
    sync::{
        Barrier,
        mpsc::{Receiver, RecvTimeoutError, SyncSender, TrySendError, sync_channel},
    },
    thread,
    time::{Duration, Instant},
};

#[derive(Clone, Copy, PartialEq, Eq)]
struct Request {
    session: u64,
    seq: u64,
    publication: Publication,
    address: Address,
    pages: usize,
}

struct Reply(Request, io::Result<Vec<u8>>);

#[derive(Debug, PartialEq, Eq)]
enum Outcome {
    Matched(usize),
    Ineligible,
    Disconnected,
    Timeout,
    WrongRequest,
    Failed,
    Incomplete,
    Changed,
    Unknown,
    Mismatch,
}

fn answer(snapshot: &Snapshot, request: Request) -> Reply {
    let identity = Request {
        publication: snapshot.publication(),
        ..request
    };
    Reply(
        identity,
        snapshot
            .read(request.address, request.pages)
            .map(|r| r.bytes),
    )
}

fn disposition(
    root: &Path,
    request: Request,
    verified: Option<&[u8]>,
    rx: Receiver<Reply>,
    deadline: Instant,
) -> Outcome {
    let Some(primary) = verified else {
        return Outcome::Ineligible;
    };
    if !(1..=16).contains(&request.pages) || primary.len() != request.pages * PAGE {
        return Outcome::Ineligible;
    }
    let Some(wait) = deadline.checked_duration_since(Instant::now()) else {
        return Outcome::Timeout;
    };
    let Reply(id, data) = match rx.recv_timeout(wait) {
        Ok(reply) => reply,
        Err(RecvTimeoutError::Disconnected) => return Outcome::Disconnected,
        Err(RecvTimeoutError::Timeout) => return Outcome::Timeout,
    };
    if id != request {
        return Outcome::WrongRequest;
    }
    let Ok(bytes) = data else {
        return Outcome::Failed;
    };
    if bytes.len() != primary.len() {
        return Outcome::Incomplete;
    }
    let equal = bytes == primary;
    let Ok(after) = segments::current(root) else {
        return Outcome::Unknown;
    };
    if Instant::now() >= deadline {
        return Outcome::Timeout;
    }
    if after != request.publication {
        return Outcome::Changed;
    }
    if equal {
        Outcome::Matched(request.pages)
    } else {
        Outcome::Mismatch
    }
}

fn queued(reply: Reply) -> Receiver<Reply> {
    let (tx, rx) = sync_channel(1);
    tx.send(reply).unwrap();
    rx
}

fn address(block: u32) -> Address {
    Address {
        tablespace: 1663,
        database: 1,
        relation: 2,
        fork: 0,
        block,
    }
}

fn primary(start: u32, n: usize) -> Vec<u8> {
    (start..start + n as u32)
        .flat_map(|b| [b as u8; PAGE])
        .collect()
}

#[derive(Clone, Copy)]
enum Completion {
    Verified(usize),
    Advice,
    Failed,
    Discarded,
    Zeroed,
    ChecksumIgnored,
    Unverified,
}

#[derive(Debug, PartialEq, Eq)]
enum Admission {
    Queued,
    Ineligible,
    Full,
    Closed,
}

struct OwnedPrefix(Request, Vec<u8>);

fn offer(
    tx: &SyncSender<OwnedPrefix>,
    request: Request,
    completion: Completion,
    source: &[u8],
    copied: &mut usize,
) -> Admission {
    let Completion::Verified(pages) = completion else {
        return Admission::Ineligible;
    };
    if !(1..=16).contains(&request.pages)
        || !(1..=request.pages).contains(&pages)
        || source.len() != request.pages * PAGE
        || request
            .address
            .block
            .checked_add(request.pages as u32 - 1)
            .is_none()
    {
        return Admission::Ineligible;
    }
    let bytes = source[..pages * PAGE].to_vec();
    *copied += bytes.len();
    match tx.try_send(OwnedPrefix(Request { pages, ..request }, bytes)) {
        Ok(()) => Admission::Queued,
        Err(TrySendError::Full(_)) => Admission::Full,
        Err(TrySendError::Disconnected(_)) => Admission::Closed,
    }
}

fn handoff(root: &Path, snapshot: &Snapshot, base: Request, deadline: Instant) {
    use Admission::*;
    use Completion::*;
    let (tx, rx) = sync_channel(2);
    let mut copied = 0;
    let full = Request {
        session: 11,
        seq: 1,
        address: address(24),
        pages: 16,
        ..base
    };
    let partial = Request {
        seq: 2,
        pages: 4,
        address: address(31),
        ..full
    };
    let retry = Request {
        seq: 3,
        pages: 2,
        address: address(33),
        ..partial
    };
    let mut invalid = 0;
    let mut payload = primary(24, 16);
    for kind in [
        Advice,
        Failed,
        Discarded,
        Zeroed,
        ChecksumIgnored,
        Unverified,
        Verified(0),
        Verified(17),
    ] {
        assert_eq!(offer(&tx, full, kind, &payload, &mut copied), Ineligible);
        invalid += 1;
    }
    for bad in [
        Request { pages: 17, ..full },
        Request { pages: 0, ..full },
        Request {
            address: address(u32::MAX),
            ..full
        },
    ] {
        assert_eq!(
            offer(&tx, bad, Verified(1), &primary(0, bad.pages), &mut copied),
            Ineligible
        );
        invalid += 1;
    }
    assert_eq!(
        offer(&tx, full, Verified(16), &payload[..PAGE], &mut copied),
        Ineligible
    );
    invalid += 1;
    assert_eq!((invalid, copied), (12, 0));
    assert_eq!(
        offer(&tx, full, Verified(16), &payload, &mut copied),
        Queued
    );
    payload.fill(255);
    let mut short = primary(31, 4);
    assert_eq!(
        offer(&tx, partial, Verified(2), &short, &mut copied),
        Queued
    );
    short.fill(255);
    let tail = primary(33, 2);
    assert_eq!(offer(&tx, retry, Verified(2), &tail, &mut copied), Full);
    let mut matched = 0;
    let mut drain = |queue: &Receiver<OwnedPrefix>, expected: Request| {
        let OwnedPrefix(req, bytes) = queue.try_recv().unwrap();
        assert!(req == expected);
        assert_eq!(bytes, primary(req.address.block, req.pages));
        assert_eq!(
            disposition(
                root,
                req,
                Some(&bytes),
                queued(answer(snapshot, req)),
                deadline
            ),
            Outcome::Matched(req.pages)
        );
        matched += req.pages;
    };
    drain(&rx, full);
    drain(
        &rx,
        Request {
            pages: 2,
            ..partial
        },
    );
    assert!(payload.iter().chain(&short).all(|&b| b == 255));
    drop(rx);
    assert_eq!(offer(&tx, retry, Verified(2), &tail, &mut copied), Closed);
    let (fresh, reader) = sync_channel(2);
    let resumed = Request {
        session: 12,
        ..retry
    };
    assert_eq!(
        offer(&fresh, resumed, Verified(2), &tail, &mut copied),
        Queued
    );
    drain(&reader, resumed);
    assert_eq!(matched, 20);
    assert_eq!(copied, 24 * PAGE);
    let (writer, stalled) = sync_channel(1);
    let limit = (Instant::now() + Duration::from_millis(10)).min(deadline);
    assert_eq!(
        disposition(root, resumed, Some(&tail), stalled, limit),
        Outcome::Timeout
    );
    assert!(matches!(
        writer.try_send(answer(snapshot, resumed)),
        Err(TrySendError::Disconnected(_))
    ));
    println!(
        "handoff eligible_pages=24 copied_bytes={copied} queued_pages=20 full_pages=2 closed_pages=2 matched_pages={matched} ineligible_events={invalid} late=1"
    );
}

fn run(root: &Path) -> io::Result<()> {
    use Outcome::*;
    let deadline = Instant::now() + Duration::from_secs(10);
    let version = |generation| Version {
        cluster: 5,
        generation,
    };
    for g in 1..=5 {
        let keys = (0..if g == 4 { 16 } else { 64 })
            .map(|b| Address {
                relation: if g == 3 { 3 } else { 2 },
                ..address(b)
            })
            .collect::<Vec<_>>();
        segments::stage(root, version(g), 32, &keys, |k| {
            let changed = (g == 2 && k.block == 31) || g == 5;
            Ok([k.block as u8 + u8::from(changed); PAGE])
        })?;
    }
    let outcomes = std::cell::RefCell::new(Vec::new());
    let compare = |path: &Path, req, bytes: Option<&[u8]>, rx, limit| {
        let result = disposition(path, req, bytes, rx, limit);
        outcomes.borrow_mut().push(format!("{result:?}"));
        result
    };
    let first = segments::publish(root, version(1), None)?;
    let snapshot = Snapshot::pin(root, first)?;
    let base = Request {
        session: 1,
        seq: 1,
        publication: first,
        address: address(31),
        pages: 4,
    };
    if let Some(mode) = std::env::args_os().nth(2) {
        match mode.to_str() {
            Some("--slots") => return slots::exercise(root, &snapshot, base, deadline),
            Some("--handoff") => handoff(root, &snapshot, base, deadline),
            _ => return Err(io::Error::other("expected --handoff or --slots")),
        }
    }
    let barrier = Barrier::new(16);
    thread::scope(|s| {
        let mut jobs = Vec::new();
        for seq in 1..=16 {
            let req = Request {
                seq,
                address: address(16 + (seq as u32 - 1) % 15 + 1),
                pages: 16,
                ..base
            };
            let (tx, rx) = sync_channel(1);
            let (reader, start) = (&snapshot, &barrier);
            s.spawn(move || {
                start.wait();
                tx.send(answer(reader, req)).unwrap();
            });
            jobs.push((req, rx));
        }
        for (req, rx) in jobs {
            let bytes = primary(req.address.block, req.pages);
            assert_eq!(compare(root, req, Some(&bytes), rx, deadline), Matched(16));
        }
    });
    let bytes = primary(31, 4);
    let req = Request { seq: 17, ..base };
    let prefix = Request { pages: 2, ..req };
    let retry = Request {
        seq: 18,
        address: address(33),
        pages: 2,
        ..req
    };
    assert_eq!(
        compare(
            root,
            prefix,
            Some(&bytes[..2 * PAGE]),
            queued(answer(&snapshot, prefix)),
            deadline
        ),
        Matched(2)
    );
    assert_eq!(
        compare(
            root,
            retry,
            Some(&bytes[2 * PAGE..]),
            queued(answer(&snapshot, retry)),
            deadline
        ),
        Matched(2)
    );

    let req = Request { seq: 19, ..req };
    let check = |rx| compare(root, req, Some(&bytes), rx, deadline);
    let read = || answer(&snapshot, req);
    let (writer, disconnected) = sync_channel(1);
    drop(writer);
    assert_eq!(check(disconnected), Disconnected);
    let fresh = Request { session: 2, ..req };
    assert_eq!(
        compare(root, fresh, Some(&bytes), queued(read()), deadline),
        WrongRequest
    );
    let reopened = Snapshot::pin(root, first)?;
    assert_eq!(
        compare(
            root,
            fresh,
            Some(&bytes),
            queued(answer(&reopened, fresh)),
            deadline
        ),
        Matched(4)
    );
    assert_eq!(
        compare(root, req, None, queued(read()), deadline),
        Ineligible
    );
    assert_eq!(
        compare(root, req, Some(&bytes), queued(read()), Instant::now()),
        Timeout
    );
    let mut wrong = read();
    wrong.1.as_mut().unwrap()[PAGE] ^= 1;
    assert_eq!(check(queued(wrong)), Mismatch);
    let mut short = read();
    short.1.as_mut().unwrap().pop();
    assert_eq!(check(queued(short)), Incomplete);
    assert_eq!(check(queued(answer(&snapshot, retry))), WrongRequest);

    let pending = queued(read());
    let mut active = first;
    for generation in 2..=5 {
        let old = Snapshot::pin(root, active)?;
        let r = Request {
            session: 2,
            seq: 20 + generation,
            publication: active,
            address: Address {
                relation: if generation == 4 { 3 } else { 2 },
                ..address(if generation == 5 { 0 } else { 31 })
            },
            ..req
        };
        let reply = answer(&old, r);
        let previous = reply.1.as_ref().unwrap().clone();
        active = segments::publish(root, version(generation), Some(active))?;
        assert_eq!(
            compare(root, r, Some(&previous), queued(reply), deadline),
            Changed
        );
        assert!(Snapshot::pin(root, old.publication()).is_err());
    }
    let restored = segments::publish(root, version(1), Some(active))?;
    assert_eq!(check(pending), Changed);
    assert_ne!(first.epoch, restored.epoch);
    let now = Snapshot::pin(root, restored)?;
    let latest = Request {
        session: 3,
        publication: restored,
        ..req
    };
    assert_eq!(
        compare(
            root,
            latest,
            Some(&bytes),
            queued(answer(&now, latest)),
            deadline
        ),
        Matched(4)
    );
    let pending = queued(answer(&now, latest));
    fs::write(
        root.join("0000000000000005-0000000000000001/0001.raw"),
        [0; PAGE * 32],
    )?;
    assert_eq!(
        compare(
            root,
            latest,
            Some(&bytes),
            queued(answer(&now, latest)),
            deadline
        ),
        Failed
    );
    fs::remove_file(root.join("CURRENT"))?;
    assert_eq!(
        compare(root, latest, Some(&bytes), pending, deadline),
        Unknown
    );
    assert_eq!(bytes, primary(31, 4));
    println!("offline {}", outcomes.into_inner().join(" "));
    Ok(())
}

fn main() -> io::Result<()> {
    let root = std::env::args_os()
        .nth(1)
        .expect("fresh synthetic directory");
    let path = Path::new(&root);
    fs::create_dir(path)?;
    run(path)
}
