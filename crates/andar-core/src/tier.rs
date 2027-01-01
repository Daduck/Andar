//! Experimental synchronous LRU with a disposable, process-private second tier.
//! Fixed pages and an in-memory directory. The sole authority is one v1 snapshot.
use crate::{
    Key, PAGE,
    cache::{Cache, Policy},
    reader::Pool,
    store::{Page, Snapshot, read_at},
};
use std::{
    fs::{File, OpenOptions},
    io::{self, ErrorKind, Seek, SeekFrom, Write},
    path::Path,
    sync::{
        Mutex,
        atomic::{AtomicU64, Ordering::Relaxed},
    },
    time::Instant,
};

struct Disk {
    file: File,
    keys: Cache<()>,
    seals: Box<[u64]>,
    #[cfg(test)]
    fail_write: bool,
}
impl Disk {
    fn new(path: &Path, slots: usize) -> io::Result<Self> {
        let file = OpenOptions::new()
            .read(true)
            .write(true)
            .create_new(true)
            .open(path)?;
        Ok(Self {
            file,
            keys: Cache::new(Policy::Lru, slots),
            seals: vec![0; slots].into_boxed_slice(),
            #[cfg(test)]
            fail_write: false,
        })
    }

    fn lookup(&mut self, source: &Snapshot, key: Key) -> io::Result<Option<Page>> {
        if self.keys.lookup(key).0.is_none() {
            return Ok(None);
        }
        let index = self.keys.find(key).unwrap();
        let mut page = [0; PAGE];
        read_at(&self.file, &mut page, (index * PAGE) as u64)?;
        if self.seals[index] != source.seal(key, &page)? {
            return Err(ErrorKind::InvalidData.into());
        }
        Ok(Some(page))
    }

    fn insert(&mut self, key: Key, bytes: &Page, seal: u64) -> io::Result<()> {
        if !self.keys.fill(key, (), true) {
            return Err(io::Error::other("disk directory conflict"));
        }
        let index = self.keys.find(key).unwrap();
        self.file.seek(SeekFrom::Start((index * PAGE) as u64))?;
        #[cfg(test)]
        if self.fail_write {
            self.file.write_all(&bytes[..1])?;
            return Err(ErrorKind::StorageFull.into());
        }
        self.file.write_all(bytes)?;
        self.seals[index] = seal;
        Ok(())
    }
}

pub struct Tier {
    source: Snapshot,
    ram: Pool,
    disk: Mutex<Option<Disk>>,
    source_attempts: AtomicU64,
    writes: AtomicU64,
    reads: AtomicU64,
    discarded: AtomicU64,
}

#[derive(Debug, Clone, Copy)]
pub struct Stats {
    pub source_attempts: u64,
    pub disk_writes: u64,
    pub disk_hits: u64,
    pub discarded: u64,
    pub duplicate_pages: usize,
}

fn check(deadline: Instant) -> io::Result<()> {
    if Instant::now() >= deadline {
        return Err(ErrorKind::TimedOut.into());
    }
    Ok(())
}

// The caller limits outstanding reads to 16. Charge 48 KiB of scratch per leader.
const SCRATCH: usize = 16 * 48 * 1024;
impl Tier {
    pub fn allocation(ram: usize, disk: usize) -> io::Result<usize> {
        if ram == 0 || ram > 65536 || disk > 131072 {
            return Err(ErrorKind::InvalidInput.into());
        }
        Ok(size_of::<Self>()
            + SCRATCH
            + Pool::extra_bytes(ram)
            + disk * (Cache::<()>::PER_SLOT + size_of::<u64>()))
    }

    /// The caller owns the scratch path and removes it after dropping this reader.
    /// No earlier file or directory can seed a new reader.
    pub fn new(
        source: Snapshot,
        ram: usize,
        file: Option<(&Path, usize)>,
        budget: usize,
    ) -> io::Result<Self> {
        let slots = file.map_or(0, |(_, n)| n);
        if Self::allocation(ram, slots)? > budget || (slots == 0 && file.is_some()) {
            return Err(ErrorKind::InvalidInput.into());
        }
        let disk = match file {
            Some((path, n)) => Some(Disk::new(path, n)?),
            None => None,
        };
        Ok(Self {
            source,
            ram: Pool::with_slots(Policy::Lru, ram),
            disk: Mutex::new(disk),
            source_attempts: AtomicU64::new(0),
            writes: AtomicU64::new(0),
            reads: AtomicU64::new(0),
            discarded: AtomicU64::new(0),
        })
    }

    /// Cooperative deadline. A synchronous system call cannot be preempted.
    /// A late result cannot satisfy the caller. Followers can time out independently.
    pub fn read(&self, key: Key, deadline: Instant) -> io::Result<Page> {
        self.read_with_admission(key, deadline, true)
    }

    /// The leader decides whether to populate either cache. A bypass can
    /// hit an existing copy or join an in-flight load without changing it.
    pub fn read_with_admission(
        &self,
        key: Key,
        deadline: Instant,
        admit: bool,
    ) -> io::Result<Page> {
        self.ram
            .bounded(
                key,
                || self.load(key, deadline, admit, || self.source.read(key)),
                deadline,
                admit,
            )
            .map(|(bytes, _)| bytes)
    }

    fn load(
        &self,
        key: Key,
        deadline: Instant,
        admit: bool,
        mut fetch: impl FnMut() -> io::Result<Page>,
    ) -> io::Result<Page> {
        check(deadline)?;
        {
            let mut slot = self.disk.lock().unwrap();
            if let Some(disk) = slot.as_mut() {
                check(deadline)?;
                match disk.lookup(&self.source, key) {
                    Ok(Some(page)) => {
                        self.reads.fetch_add(1, Relaxed);
                        check(deadline)?;
                        return Ok(page);
                    }
                    Ok(None) => {}
                    Err(_) => {
                        *slot = None;
                        self.discarded.fetch_add(1, Relaxed);
                    }
                }
            }
        }
        let mut retries = 0;
        let page = loop {
            check(deadline)?;
            self.source_attempts.fetch_add(1, Relaxed);
            match fetch() {
                Err(err)
                    if retries < 1
                        && matches!(err.kind(), ErrorKind::Interrupted | ErrorKind::WouldBlock) =>
                {
                    retries += 1
                }
                other => break other?,
            }
        };
        check(deadline)?;
        if !admit {
            return Ok(page);
        }
        let mut slot = self.disk.lock().unwrap();
        if let Some(disk) = slot.as_mut() {
            check(deadline)?;
            let seal = self.source.seal(key, &page)?;
            if disk.insert(key, &page, seal).is_err() {
                // Discard the entire private directory, including any partial write.
                *slot = None;
                self.discarded.fetch_add(1, Relaxed);
            } else {
                self.writes.fetch_add(1, Relaxed);
            }
        }
        check(deadline)?;
        Ok(page)
    }

    pub fn attempts(&self) -> u64 {
        self.source_attempts.load(Relaxed)
    }

    /// Sample after all workers have joined.
    pub fn stats(&self) -> Stats {
        let slot = self.disk.lock().unwrap();
        Stats {
            source_attempts: self.source_attempts.load(Relaxed),
            disk_writes: self.writes.load(Relaxed),
            disk_hits: self.reads.load(Relaxed),
            discarded: self.discarded.load(Relaxed),
            duplicate_pages: slot.as_ref().map_or(0, |d| self.ram.overlap(&d.keys)),
        }
    }
}

#[cfg(test)]
mod tests {
    use super::*;
    use crate::store::Layout;
    use std::{
        fs,
        time::{Duration, SystemTime},
    };
    fn end() -> Instant {
        Instant::now() + Duration::from_secs(5)
    }
    #[test]
    fn one_failed_fill_wakes_all_followers() -> io::Result<()> {
        use std::{sync::mpsc, thread};
        let base = std::env::temp_dir().join(format!(
            "tier-load-{}-{}",
            std::process::id(),
            SystemTime::now()
                .duration_since(SystemTime::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir(&base)?;
        let src = base.join("source");
        let layout = Layout {
            half: 1,
            generation: 4,
        };
        layout.create(&src, |_| Ok([3; PAGE]))?;
        let key = layout.keys().next().unwrap();
        let t = Tier::new(
            Snapshot::open(&src, layout)?,
            1,
            Some((&base.join("cache"), 1)),
            Tier::allocation(1, 1)?,
        )?;
        let reader = &t;
        for fail in [true, false] {
            let (start, ready) = mpsc::channel();
            let limit = end();
            thread::scope(|s| {
                let leader = s.spawn(move || {
                    reader
                        .ram
                        .bounded(
                            key,
                            || {
                                reader.load(key, limit, true, || {
                                    start.send(()).unwrap();
                                    while reader.ram.waiting(key) != 15 {
                                        assert!(Instant::now() < limit);
                                        thread::yield_now();
                                    }
                                    if fail {
                                        Err(ErrorKind::UnexpectedEof.into())
                                    } else {
                                        reader.source.read(key)
                                    }
                                })
                            },
                            limit,
                            true,
                        )
                        .map(|p| p.0)
                });
                ready.recv_timeout(Duration::from_secs(5)).unwrap();
                let mut jobs = vec![leader];
                for _ in 1..16 {
                    jobs.push(s.spawn(|| reader.read(key, limit)));
                }
                for job in jobs {
                    let result = job.join().unwrap();
                    if fail {
                        assert_eq!(result.unwrap_err().kind(), ErrorKind::UnexpectedEof);
                    } else {
                        assert_eq!(result.unwrap(), [3; PAGE]);
                    }
                }
            });
            assert_eq!(t.stats().source_attempts, if fail { 1 } else { 2 });
            assert_eq!(t.stats().disk_writes, u64::from(!fail));
        }
        drop(t);
        fs::remove_dir_all(base)
    }

    #[test]
    fn disposable_copies_and_source_failures() -> io::Result<()> {
        let dir = std::env::temp_dir().join(format!(
            "tier-{}-{}",
            std::process::id(),
            SystemTime::now()
                .duration_since(SystemTime::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir(&dir)?;
        let path = dir.join("source");
        let layout = Layout {
            half: 1,
            generation: 1,
        };
        layout.create(&path, |k| Ok([k.dataset as u8; PAGE]))?;
        let a = layout.keys().next().unwrap();
        let b = layout.keys().last().unwrap();
        let budget = Tier::allocation(1, 2)?;
        let bypass = Tier::new(
            Snapshot::open(&path, layout)?,
            1,
            Some((&dir.join("bypass"), 2)),
            budget,
        )?;
        for _ in 0..2 {
            assert_eq!(bypass.read_with_admission(a, end(), false)?, [1; PAGE]);
        }
        assert_eq!(bypass.attempts(), 2);
        assert_eq!(bypass.stats().disk_writes, 0);
        bypass.read(a, end())?;
        bypass.read(b, end())?;
        assert_eq!(bypass.read_with_admission(a, end(), false)?, [1; PAGE]);
        assert_eq!(bypass.stats().disk_hits, 1);
        assert_eq!(bypass.read_with_admission(b, end(), false)?, [2; PAGE]);
        assert_eq!(bypass.stats().disk_hits, 1);
        drop(bypass);
        for fault in 0..4 {
            let copy = dir.join(fault.to_string());
            let open = |cap| Tier::new(Snapshot::open(&path, layout)?, 1, Some((&copy, 2)), cap);
            assert!(open(budget - 1).is_err());
            let t = open(budget)?;
            assert_eq!(
                t.read(a, Instant::now()).unwrap_err().kind(),
                ErrorKind::TimedOut
            );
            assert_eq!(t.stats().source_attempts, 0);
            assert_eq!(t.read(a, end())?, [1; PAGE]);
            if fault == 3 {
                t.disk.lock().unwrap().as_mut().unwrap().fail_write = true;
            }
            assert_eq!(t.read(b, end())?, [2; PAGE]);
            if fault == 1 {
                OpenOptions::new()
                    .write(true)
                    .open(&copy)?
                    .write_all(&[0])?;
            }
            if fault == 2 {
                OpenOptions::new().write(true).open(&copy)?.set_len(1)?;
            }
            assert_eq!(t.read(a, end())?, [1; PAGE]);
            assert_eq!(t.read(a, end())?, [1; PAGE]);
            let s = t.stats();
            assert_eq!(s.source_attempts, if fault == 0 { 2 } else { 3 });
            assert_eq!(s.discarded, u64::from(fault != 0));
            assert_eq!(s.disk_hits, u64::from(fault == 0));
            assert_eq!(s.duplicate_pages, usize::from(fault == 0));
            drop(t);
            assert!(open(budget).is_err());
        }
        let next = Layout {
            generation: 2,
            ..layout
        };
        assert!(Snapshot::open(&path, next).is_err());
        let latest = dir.join("latest");
        next.create(&latest, |_| Ok([9; PAGE]))?;
        let t = Tier::new(
            Snapshot::open(&latest, next)?,
            1,
            Some((&dir.join("fresh"), 2)),
            budget,
        )?;
        assert_eq!(t.read(a, end())?, [9; PAGE]);
        drop(t);
        let t = Tier::new(Snapshot::open(&path, layout)?, 1, None, budget)?;
        let mut first = true;
        assert_eq!(
            t.load(a, end(), true, || if std::mem::take(&mut first) {
                Err(ErrorKind::Interrupted.into())
            } else {
                t.source.read(a)
            })?,
            [1; PAGE]
        );
        assert_eq!(t.stats().source_attempts, 2);
        assert_eq!(
            t.load(a, end(), true, || Err(ErrorKind::WouldBlock.into()))
                .unwrap_err()
                .kind(),
            ErrorKind::WouldBlock
        );
        assert_eq!(t.stats().source_attempts, 4);
        let mut f = OpenOptions::new().write(true).open(&path)?;
        f.seek(SeekFrom::Start(32))?;
        f.write_all(&[0])?;
        assert_eq!(t.read(a, end()).unwrap_err().kind(), ErrorKind::InvalidData);
        f.set_len(32)?;
        assert_eq!(
            t.read(a, end()).unwrap_err().kind(),
            ErrorKind::UnexpectedEof
        );
        assert_eq!(t.stats().source_attempts, 6);
        drop((f, t));
        fs::remove_dir_all(dir)
    }
}
