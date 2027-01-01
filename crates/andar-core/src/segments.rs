//! Experimental ANDARP02. One trusted writer and immutable, local generations.
//! A single rename publishes the pointer. No deletion, WAL or power-loss guarantee.
use crate::{
    PAGE,
    store::{Page, checksum, read_at},
};
use std::{
    fs::{self, File},
    io::{self, BufWriter, Error, ErrorKind, Read, Write},
    path::{Path, PathBuf},
    sync::{Mutex, RwLock, RwLockWriteGuard},
};

const MAGIC: &[u8; 8] = b"ANDARP02";
const HEADER: usize = 32;
const ENTRY: usize = 28;
const LIMIT: usize = 65536;
pub const CAPACITIES: [usize; 5] = [32, 128, 512, 2048, 8192];

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Version {
    pub cluster: u64,
    pub generation: u64,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq, Ord, PartialOrd)]
pub struct Address {
    pub tablespace: u32,
    pub database: u32,
    pub relation: u32,
    pub fork: u32,
    pub block: u32,
}

#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub struct Publication {
    pub version: Version,
    pub epoch: u64,
    manifest: u64,
}

fn require(ok: bool, message: &'static str) -> io::Result<()> {
    if ok {
        Ok(())
    } else {
        Err(Error::new(ErrorKind::InvalidData, message))
    }
}

impl Version {
    fn directory(self, root: &Path) -> PathBuf {
        root.join(format!("{:016x}-{:016x}", self.cluster, self.generation))
    }

    fn header(self) -> Vec<u8> {
        let mut bytes = MAGIC.to_vec();
        bytes.extend(self.cluster.to_le_bytes());
        bytes.extend(self.generation.to_le_bytes());
        bytes
    }
}

impl Address {
    fn encode(self) -> [u8; 20] {
        let mut raw = [0; 20];
        for (out, field) in raw.as_chunks_mut::<4>().0.iter_mut().zip([
            self.tablespace,
            self.database,
            self.relation,
            self.fork,
            self.block,
        ]) {
            out.copy_from_slice(&field.to_le_bytes());
        }
        raw
    }
}

fn word(bytes: &[u8]) -> u32 {
    u32::from_le_bytes(bytes[..4].try_into().unwrap())
}

fn wide(bytes: &[u8]) -> u64 {
    u64::from_le_bytes(bytes[..8].try_into().unwrap())
}

fn seal(bytes: &mut Vec<u8>) {
    bytes.extend(checksum(0, bytes).to_le_bytes());
}

// Bound allocation independently of the untrusted length fields.
fn checked_file(path: &Path, max: usize) -> io::Result<Vec<u8>> {
    let mut bytes = Vec::new();
    File::open(path)?
        .take(max as u64 + 1)
        .read_to_end(&mut bytes)?;
    require(
        (HEADER + 8..=max).contains(&bytes.len()),
        "invalid metadata length",
    )?;
    let end = bytes.len() - 8;
    require(
        checksum(0, &bytes[..end]) == wide(&bytes[end..]),
        "metadata checksum",
    )?;
    Ok(bytes)
}

fn segment(dir: &Path, index: usize) -> PathBuf {
    dir.join(format!("{index:04}.raw"))
}

/// Stage in a new directory. A failed stage consumes this version but cannot change CURRENT.
pub fn stage(
    root: &Path,
    version: Version,
    capacity: usize,
    keys: &[Address],
    mut source: impl FnMut(Address) -> io::Result<Page>,
) -> io::Result<()> {
    require(
        CAPACITIES.contains(&capacity) && (1..=LIMIT).contains(&keys.len()),
        "unsupported segment layout",
    )?;
    require(
        keys.windows(2).all(|p| p[0] < p[1]),
        "keys must be strictly ordered",
    )?;
    let dir = version.directory(root);
    fs::create_dir(&dir)?;
    let mut bytes = version.header();
    let seed = checksum(0, &bytes);
    bytes.extend((capacity as u32).to_le_bytes());
    bytes.extend((keys.len() as u32).to_le_bytes());
    for (i, chunk) in keys.chunks(capacity).enumerate() {
        let mut out = BufWriter::with_capacity(256 * 1024, File::create_new(segment(&dir, i))?);
        for &key in chunk {
            let page = source(key)?;
            out.write_all(&page)?;
            bytes.extend(key.encode());
            bytes.extend(checksum(checksum(seed, &key.encode()), &page).to_le_bytes());
        }
        out.flush()?;
        out.get_ref().sync_all()?;
    }
    seal(&mut bytes);
    let mut file = File::create_new(dir.join("manifest"))?;
    file.write_all(&bytes)?;
    file.sync_all()
}

/// Completed phases in the optional diagnostic path. Acquisition is timed
/// separately from file selection. Release includes descriptor close for the unretained path.
#[derive(Clone, Copy, Debug, Eq, PartialEq)]
pub enum Phase {
    Lookup,
    Allocate,
    Open,
    Reuse,
    Read,
    Release,
    Verify,
    Lock,
}

#[derive(Default)]
struct Set {
    files: Vec<(usize, File)>,
}

impl Set {
    fn find(&self, index: usize) -> Option<&File> {
        self.files.iter().find(|f| f.0 == index).map(|f| &f.1)
    }
}

struct Shared {
    sets: Vec<RwLock<Set>>,
    ways: usize,
}

impl Shared {
    fn fetch(
        &self,
        dir: &Path,
        index: usize,
        offset: u64,
        dst: &mut [u8],
        phase: &mut impl FnMut(Phase),
    ) -> io::Result<()> {
        let set = &self.sets[index % self.sets.len()];
        let guard = set
            .read()
            .map_err(|_| Error::other("poisoned handle set"))?;
        phase(Phase::Lock);
        let guard = if guard.find(index).is_some() {
            phase(Phase::Reuse);
            guard
        } else {
            drop(guard);
            let mut writer = set
                .write()
                .map_err(|_| Error::other("poisoned handle set"))?;
            phase(Phase::Lock);
            // Another reader may have filled the set while we were waiting.
            if writer.find(index).is_none() {
                if writer.files.len() == self.ways {
                    writer.files.remove(0);
                }
                writer.files.push((index, File::open(segment(dir, index))?));
                phase(Phase::Open);
            } else {
                phase(Phase::Reuse);
            }
            RwLockWriteGuard::downgrade(writer)
        };
        // Keep the guard across positioned I/O. No cloned descriptor can
        // outlive eviction or cause transient overcommit.
        read_at(guard.find(index).unwrap(), dst, offset)?;
        phase(Phase::Read);
        Ok(())
    }
}

pub struct Snapshot {
    shared: Option<Shared>,
    handles: Vec<Mutex<Option<(usize, File)>>>,
    dir: PathBuf,
    capacity: usize,
    entries: Vec<(Address, u64)>,
    seed: u64,
    publication: Publication,
}

pub struct Range {
    pub bytes: Vec<u8>,
    pub requests: usize,
    /// Counterfactual cold object traffic, with no reuse between calls.
    pub whole_segment_bytes: usize,
}

impl Snapshot {
    fn load(root: &Path, version: Version, epoch: u64) -> io::Result<Self> {
        let dir = version.directory(root);
        let raw = checked_file(&dir.join("manifest"), HEADER + LIMIT * ENTRY + 8)?;
        require(raw[..24] == version.header(), "wrong manifest identity")?;
        let capacity = word(&raw[24..]) as usize;
        let n = word(&raw[28..]) as usize;
        require(
            CAPACITIES.contains(&capacity)
                && (1..=LIMIT).contains(&n)
                && raw.len() == HEADER + n * ENTRY + 8,
            "invalid manifest",
        )?;
        let mut entries = Vec::with_capacity(n);
        for row in raw[HEADER..HEADER + n * ENTRY].as_chunks::<ENTRY>().0 {
            let key = Address {
                tablespace: word(row),
                database: word(&row[4..]),
                relation: word(&row[8..]),
                fork: word(&row[12..]),
                block: word(&row[16..]),
            };
            entries.push((key, wide(&row[20..])));
        }
        require(
            entries.windows(2).all(|p| p[0].0 < p[1].0),
            "ambiguous manifest",
        )?;
        for (i, chunk) in entries.chunks(capacity).enumerate() {
            require(
                fs::metadata(segment(&dir, i))?.len() == (chunk.len() * PAGE) as u64,
                "segment length",
            )?;
        }
        let publication = Publication {
            version,
            epoch,
            manifest: wide(&raw[raw.len() - 8..]),
        };
        Ok(Self {
            shared: None,
            handles: Vec::new(),
            dir,
            capacity,
            entries,
            seed: checksum(0, &raw[..24]),
            publication,
        })
    }

    pub fn pin(root: &Path, expected: Publication) -> io::Result<Self> {
        require(current(root)? == expected, "stale publication")?;
        let snapshot = Self::load(root, expected.version, expected.epoch)?;
        require(snapshot.publication == expected, "substituted manifest")?;
        Ok(snapshot)
    }

    /// One direct-mapped slot per permitted file. The default retains none.
    /// Slots are private to the pinned snapshot, including after rollback.
    pub fn with_handles(mut self, count: usize) -> io::Result<Self> {
        if count > 64 {
            return Err(Error::new(ErrorKind::InvalidInput, "handle budget"));
        }
        self.shared = None;
        self.handles = (0..count).map(|_| Mutex::new(None)).collect();
        Ok(self)
    }

    /// Experimental shared reads with one or two files per FIFO set.
    pub fn with_shared_handles(mut self, count: usize, ways: usize) -> io::Result<Self> {
        if !(1..=64).contains(&count) || !matches!(ways, 1 | 2) || !count.is_multiple_of(ways) {
            return Err(Error::new(ErrorKind::InvalidInput, "shared handle budget"));
        }
        self.handles.clear();
        self.shared = Some(Shared {
            sets: (0..count / ways)
                .map(|_| RwLock::new(Set::default()))
                .collect(),
            ways,
        });
        Ok(self)
    }

    fn fetch(
        &self,
        index: usize,
        offset: u64,
        dst: &mut [u8],
        phase: &mut impl FnMut(Phase),
    ) -> io::Result<()> {
        if let Some(shared) = &self.shared {
            shared.fetch(&self.dir, index, offset, dst, phase)?;
        } else if self.handles.is_empty() {
            let file = File::open(segment(&self.dir, index))?;
            phase(Phase::Open);
            read_at(&file, dst, offset)?;
            phase(Phase::Read);
        } else {
            let mut slot = self.handles[index % self.handles.len()]
                .lock()
                .map_err(|_| Error::other("poisoned handle slot"))?;
            phase(Phase::Lock);
            if !matches!(&*slot, Some((n, _)) if *n == index) {
                // Release before opening to bound even transient descriptors.
                *slot = None;
                *slot = Some((index, File::open(segment(&self.dir, index))?));
                phase(Phase::Open);
            } else {
                phase(Phase::Reuse);
            }
            read_at(&slot.as_ref().unwrap().1, dst, offset)?;
            phase(Phase::Read);
        }
        phase(Phase::Release);
        Ok(())
    }

    pub fn publication(&self) -> Publication {
        self.publication
    }

    fn verify(&self, first: usize, data: &[u8]) -> io::Result<()> {
        for (i, page) in data.as_chunks::<PAGE>().0.iter().enumerate() {
            let (key, expected) = self.entries[first + i];
            require(
                checksum(checksum(self.seed, &key.encode()), page) == expected,
                "page checksum",
            )?;
        }
        Ok(())
    }

    /// Reject a gap or a key change before issuing I/O. Never return a partial range.
    pub fn read(&self, start: Address, count: usize) -> io::Result<Range> {
        self.read_profiled(start, count, |_| {})
    }

    /// The callback may run inside a slot lock and must not re-enter this snapshot.
    pub fn read_profiled(
        &self,
        start: Address,
        count: usize,
        mut phase: impl FnMut(Phase),
    ) -> io::Result<Range> {
        if !(1..=16).contains(&count) {
            return Err(Error::new(ErrorKind::InvalidInput, "range length"));
        }
        let first = self
            .entries
            .binary_search_by_key(&start, |r| r.0)
            .map_err(|_| Error::new(ErrorKind::InvalidInput, "unknown page"))?;
        let end = first + count;
        let last = Address {
            block: start
                .block
                .checked_add(count as u32 - 1)
                .ok_or_else(|| Error::new(ErrorKind::InvalidInput, "block overflow"))?,
            ..start
        };
        if self.entries.get(end - 1).map(|r| r.0) != Some(last) {
            return Err(Error::new(ErrorKind::InvalidInput, "noncontiguous range"));
        }
        phase(Phase::Lookup);
        let mut bytes = vec![0; count * PAGE];
        phase(Phase::Allocate);
        let (mut requests, mut whole_segment_bytes) = (0, 0);
        let mut pos = first;
        while pos < end {
            let index = pos / self.capacity;
            let next = end.min((index + 1) * self.capacity);
            self.fetch(
                index,
                ((pos % self.capacity) * PAGE) as u64,
                &mut bytes[(pos - first) * PAGE..(next - first) * PAGE],
                &mut phase,
            )?;
            requests += 1;
            whole_segment_bytes += self
                .capacity
                .min(self.entries.len() - index * self.capacity)
                * PAGE;
            pos = next;
        }
        self.verify(first, &bytes)?;
        phase(Phase::Verify);
        Ok(Range {
            bytes,
            requests,
            whole_segment_bytes,
        })
    }
}

pub fn current(root: &Path) -> io::Result<Publication> {
    let raw = checked_file(&root.join("CURRENT"), 48)?;
    require(
        raw.len() == 48 && &raw[..8] == MAGIC && wide(&raw[24..]) > 0,
        "invalid pointer",
    )?;
    Ok(Publication {
        version: Version {
            cluster: wide(&raw[8..]),
            generation: wide(&raw[16..]),
        },
        epoch: wide(&raw[24..]),
        manifest: wide(&raw[32..]),
    })
}

fn prepare(
    root: &Path,
    version: Version,
    previous: Option<Publication>,
) -> io::Result<Publication> {
    let epoch = match previous {
        Some(old) => {
            require(
                old.version.cluster == version.cluster && current(root)? == old,
                "stale or foreign publisher",
            )?;
            old.epoch
                .checked_add(1)
                .ok_or_else(|| Error::other("epoch exhausted"))?
        }
        None => {
            require(!root.join("CURRENT").try_exists()?, "already published")?;
            1
        }
    };
    let snapshot = Snapshot::load(root, version, epoch)?;
    let mut page = [0; PAGE];
    for (i, chunk) in snapshot.entries.chunks(snapshot.capacity).enumerate() {
        let mut file = File::open(segment(&snapshot.dir, i))?;
        for j in 0..chunk.len() {
            file.read_exact(&mut page)?;
            snapshot.verify(i * snapshot.capacity + j, &page)?;
        }
    }
    let published = snapshot.publication;
    let mut bytes = version.header();
    bytes.extend(epoch.to_le_bytes());
    bytes.extend(published.manifest.to_le_bytes());
    seal(&mut bytes);
    // Single writer owns this scratch file. A prior interrupted switch can leave it behind.
    let mut file = File::create(root.join("CURRENT.next"))?;
    file.write_all(&bytes)?;
    file.sync_all()?;
    Ok(published)
}

/// Publish or roll back to an existing verified version. Serialize writers externally.
pub fn publish(
    root: &Path,
    version: Version,
    previous: Option<Publication>,
) -> io::Result<Publication> {
    let published = prepare(root, version, previous)?;
    fs::rename(root.join("CURRENT.next"), root.join("CURRENT"))?;
    Ok(published)
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::{env, time::SystemTime};

    const A: Version = Version {
        cluster: 7,
        generation: 1,
    };
    const B: Version = Version {
        cluster: 7,
        generation: 2,
    };
    fn key(block: u32) -> Address {
        Address {
            tablespace: 1663,
            database: 5,
            relation: 9,
            fork: 0,
            block,
        }
    }
    fn fixture(name: &str) -> (PathBuf, Vec<Address>, Publication) {
        let path = env::temp_dir().join(format!(
            "andar-segment-{name}-{}-{}",
            std::process::id(),
            SystemTime::now()
                .duration_since(SystemTime::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        fs::create_dir(&path).unwrap();
        let keys: Vec<_> = (0..35).map(key).collect();
        stage(&path, A, 32, &keys, |k| Ok([k.block as u8; PAGE])).unwrap();
        let first = publish(&path, A, None).unwrap();
        (path, keys, first)
    }

    #[test]
    fn exact_ranges_and_rollback() -> io::Result<()> {
        let (root, keys, a) = fixture("rollback");
        let pinned = Snapshot::pin(&root, a)?;
        let range = pinned.read(key(31), 4)?;
        assert_eq!((range.requests, range.whole_segment_bytes), (2, 35 * PAGE));
        assert_eq!(
            range.bytes,
            (31..35).flat_map(|x| [x; PAGE]).collect::<Vec<u8>>()
        );
        for len in [0, 5, 17, usize::MAX] {
            assert!(pinned.read(key(31), len).is_err());
        }
        for address in [
            Address {
                database: 6,
                ..key(0)
            },
            Address {
                tablespace: 1,
                ..key(0)
            },
            Address {
                relation: 10,
                ..key(0)
            },
            Address { fork: 1, ..key(0) },
        ] {
            assert!(pinned.read(address, 1).is_err());
        }
        assert!(stage(&root, A, 32, &keys, |_| Ok([9; PAGE])).is_err());
        assert!(publish(&root, Version { cluster: 8, ..A }, Some(a)).is_err());
        stage(&root, B, 32, &keys, |_| Ok([99; PAGE]))?;
        let b = publish(&root, B, Some(a))?;
        let reader = Snapshot::pin(&root, b)?;
        assert!(Snapshot::pin(&root, a).is_err());
        assert!(publish(&root, A, Some(a)).is_err());
        assert_eq!(pinned.read(key(10), 1)?.bytes, vec![10; PAGE]);
        let back = publish(&root, A, Some(b))?;
        assert_eq!(back.epoch, 3);
        assert!(Snapshot::pin(&root, a).is_err());
        assert_eq!(reader.read(key(10), 1)?.bytes, vec![99; PAGE]);
        assert_eq!(
            Snapshot::pin(&root, back)?.read(key(10), 1)?.bytes,
            vec![10; PAGE]
        );
        fs::remove_dir_all(root)
    }

    #[test]
    fn interrupted_stages_and_switch() -> io::Result<()> {
        let (root, keys, first) = fixture("stop");
        for at in [0, 1, 31, 32, 34] {
            let v = Version {
                generation: 10 + u64::from(at),
                ..A
            };
            assert!(
                stage(&root, v, 32, &keys, |k| if k.block == at {
                    Err(Error::other("stop"))
                } else {
                    Ok([1; PAGE])
                })
                .is_err()
            );
            assert!(publish(&root, v, Some(first)).is_err());
            assert_eq!(current(&root)?, first);
        }
        let mut sparse = vec![key(0), key(2), Address { fork: 1, ..key(3) }, key(u32::MAX)];
        sparse.sort();
        stage(&root, B, 32, &sparse, |_| Ok([1; PAGE]))?;
        let dir = B.directory(&root);
        let manifest = dir.join("manifest");
        let bytes = fs::read(&manifest)?;
        for size in [0, 1, 32, bytes.len() - 1] {
            fs::write(&manifest, &bytes[..size])?;
            assert!(publish(&root, B, Some(first)).is_err());
            assert_eq!(current(&root)?, first);
        }
        fs::write(&manifest, &bytes)?;
        prepare(&root, B, Some(first))?;
        assert_eq!(current(&root)?, first);
        fs::write(root.join("CURRENT.next"), b"cut")?;
        assert_eq!(current(&root)?, first);
        let second = publish(&root, B, Some(first))?;
        let snap = Snapshot::pin(&root, second)?;
        for block in [0, 2, u32::MAX] {
            assert!(snap.read(key(block), 2).is_err());
        }
        fs::write(root.join("CURRENT"), b"cut")?;
        assert!(current(&root).is_err());
        assert!(publish(&root, A, None).is_err());
        fs::remove_dir_all(root)
    }

    #[test]
    fn bounded_concurrent_handles() -> io::Result<()> {
        let (root, keys, a) = fixture("handles");
        assert!(Snapshot::pin(&root, a)?.with_handles(65).is_err());
        for (limit, ways) in [(0, 1), (3, 2), (1, 0), (65, 1), (12, 3)] {
            assert!(
                Snapshot::pin(&root, a)?
                    .with_shared_handles(limit, ways)
                    .is_err()
            );
        }
        for (limit, expected, ways) in [
            (0, 4, 0),
            (1, 4, 0),
            (2, 2, 0),
            (64, 2, 0),
            (1, 4, 1),
            (2, 2, 1),
            (2, 2, 2),
            (64, 2, 2),
        ] {
            let s = Snapshot::pin(&root, a)?;
            let s = if ways == 0 {
                s.with_handles(limit)?
            } else {
                s.with_shared_handles(limit, ways)?
            };
            let mut opens = 0;
            for _ in 0..2 {
                s.read_profiled(key(31), 4, |p| opens += usize::from(p == Phase::Open))?;
            }
            assert_eq!(opens, expected);
            std::thread::scope(|scope| {
                for i in 0..16 {
                    let s = &s;
                    scope.spawn(move || {
                        for j in 0..32 {
                            let n = (i + j) % 32;
                            let r = s.read(key(n), 4).unwrap();
                            for (i, p) in r.bytes.as_chunks::<PAGE>().0.iter().enumerate() {
                                assert_eq!(p, &[(n as usize + i) as u8; PAGE]);
                            }
                        }
                    });
                }
            });
            if let Some(shared) = &s.shared {
                assert_eq!(shared.sets.len() * shared.ways, limit);
                for set in &shared.sets {
                    assert!(set.read().unwrap().files.len() <= ways);
                }
            }
            assert!(
                s.handles
                    .iter()
                    .filter(|h| h.lock().unwrap().is_some())
                    .count()
                    <= limit
            );
        }
        let old = Snapshot::pin(&root, a)?.with_handles(1)?;
        old.read(key(32), 1)?;
        stage(&root, B, 32, &keys, |_| Ok([99; PAGE]))?;
        let b = publish(&root, B, Some(a))?;
        let current = Snapshot::pin(&root, b)?.with_handles(1)?;
        let shared = Snapshot::pin(&root, b)?.with_shared_handles(2, 2)?;
        assert_eq!(shared.read(key(32), 1)?.bytes, vec![99; PAGE]);
        assert_eq!(current.read(key(32), 1)?.bytes, vec![99; PAGE]);
        assert_eq!(old.read(key(32), 1)?.bytes, vec![32; PAGE]);
        fs::write(segment(&B.directory(&root), 1), [0; PAGE * 3])?;
        assert!(current.read(key(32), 1).is_err());
        let rollback = publish(&root, A, Some(b))?;
        assert_eq!(rollback.epoch, 3);
        assert!(shared.read(key(31), 2).is_err());
        drop((current, old, shared));
        fs::remove_dir_all(root)
    }

    #[test]
    fn process_exit_at_publication() -> io::Result<()> {
        const CHILD: &str = "ANDAR_SEGMENT_TEST_DIR";
        if let Some(path) = env::var_os(CHILD) {
            let path = PathBuf::from(path);
            let root = path.as_path();
            let old = current(root)?;
            if env::var_os("ANDAR_SEGMENT_TEST_SWITCH").is_some() {
                publish(root, B, Some(old))?;
            } else {
                prepare(root, B, Some(old))?;
            }
            // Exit without unwinding or cleaning up staged files.
            std::process::exit(73);
        }

        let (root, keys, first) = fixture("exit");
        stage(&root, B, 32, &keys, |_| Ok([42; PAGE]))?;
        for switch in [false, true] {
            let mut child = std::process::Command::new(env::current_exe()?);
            child
                .args(["--exact", "segments::tests::process_exit_at_publication"])
                .env(CHILD, &root)
                .env_remove("ANDAR_SEGMENT_TEST_SWITCH");
            if switch {
                child.env("ANDAR_SEGMENT_TEST_SWITCH", "yes");
            }
            assert_eq!(child.status()?.code(), Some(73));
            let found = current(&root)?;
            if switch {
                assert_eq!((found.version, found.epoch), (B, 2));
            } else {
                assert_eq!(found, first);
                assert!(root.join("CURRENT.next").is_file());
            }
            let reader = Snapshot::pin(&root, found)?;
            for k in &keys {
                let byte = if switch { 42 } else { k.block as u8 };
                assert_eq!(reader.read(*k, 1)?.bytes, vec![byte; PAGE]);
            }
        }
        let back = publish(&root, A, Some(current(&root)?))?;
        assert_eq!((back.version, back.epoch), (A, 3));
        fs::remove_dir_all(root)
    }

    #[test]
    fn substituted_and_damaged_segments() -> io::Result<()> {
        let (root, keys, a) = fixture("damage");
        stage(&root, B, 32, &keys, |_| Ok([42; PAGE]))?;
        let dir = B.directory(&root);
        let path = segment(&dir, 1);
        let raw = fs::read(&path)?;
        fs::copy(segment(&A.directory(&root), 1), &path)?;
        assert!(publish(&root, B, Some(a)).is_err());
        assert_eq!(current(&root)?, a);
        fs::write(&path, &raw)?;
        let b = publish(&root, B, Some(a))?;
        let snap = Snapshot::pin(&root, b)?;
        let mut damaged = raw.clone();
        damaged[0] ^= 1;
        fs::write(&path, damaged)?;
        assert!(snap.read(key(31), 2).is_err());
        fs::write(&path, &raw[..raw.len() - 1])?;
        assert!(Snapshot::pin(&root, b).is_err());
        fs::remove_file(&path)?;
        assert!(snap.read(key(32), 1).is_err());
        fs::write(&path, raw)?;
        fs::copy(A.directory(&root).join("manifest"), dir.join("manifest"))?;
        assert!(Snapshot::pin(&root, b).is_err());
        let rollback = publish(&root, A, Some(b))?;
        assert_eq!(Snapshot::pin(&root, rollback)?.publication(), rollback);
        fs::remove_dir_all(root)
    }
}
