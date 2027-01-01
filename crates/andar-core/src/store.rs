//! Immutable, dense snapshots. A snapshot owns one file and never reuses a cache.
use crate::{Key, PAGE};
use std::{
    fs::File,
    io::{self, BufWriter, Error, ErrorKind, Read, Write},
    path::Path,
};

pub type Page = [u8; PAGE];
const HEADER: usize = 32;
const RECORD: usize = PAGE + 8;
const MAX_HALF: u32 = 32768;

#[derive(Clone, Copy, Debug, PartialEq, Eq)]
pub struct Layout {
    pub generation: u64,
    pub half: u32,
}

impl Layout {
    fn header(self) -> io::Result<[u8; HEADER]> {
        if !(1..=MAX_HALF).contains(&self.half) {
            return Err(Error::new(
                ErrorKind::InvalidInput,
                "unsupported snapshot size",
            ));
        }
        let mut bytes = [0; HEADER];
        bytes[..8].copy_from_slice(b"ANDARP01");
        bytes[8..12].copy_from_slice(&(PAGE as u32).to_le_bytes());
        bytes[12..16].copy_from_slice(&self.half.to_le_bytes());
        bytes[16..24].copy_from_slice(&self.generation.to_le_bytes());
        let check = checksum(0, &bytes[..24]);
        bytes[24..].copy_from_slice(&check.to_le_bytes());
        Ok(bytes)
    }
    pub fn file_bytes(self) -> u64 {
        HEADER as u64 + 2 * u64::from(self.half) * RECORD as u64
    }
    pub fn keys(self) -> impl Iterator<Item = Key> {
        (1..=2).flat_map(move |dataset| {
            (0..self.half).map(move |block| Key {
                dataset,
                relation: 1,
                block,
            })
        })
    }
    fn index(self, key: Key) -> io::Result<u64> {
        if !(1..=2).contains(&key.dataset) || key.relation != 1 || key.block >= self.half {
            return Err(Error::new(
                ErrorKind::InvalidInput,
                format!("key outside snapshot: {key:?}"),
            ));
        }
        Ok(u64::from(key.dataset - 1) * u64::from(self.half) + u64::from(key.block))
    }
    fn check(self, key: Key, bytes: &[u8]) -> io::Result<u64> {
        Ok(checksum(
            checksum(self.generation, &self.index(key)?.to_le_bytes()),
            bytes,
        ))
    }
    /// Never replaces a prior snapshot. Discard an incomplete file on failure.
    pub fn create(
        self,
        path: &Path,
        mut source: impl FnMut(Key) -> io::Result<Page>,
    ) -> io::Result<()> {
        let header = self.header()?;
        let mut out = BufWriter::with_capacity(256 * 1024, File::create_new(path)?);
        out.write_all(&header)?;
        for key in self.keys() {
            let bytes = source(key)?;
            out.write_all(&bytes)?;
            out.write_all(&self.check(key, &bytes)?.to_le_bytes())?;
        }
        out.flush()?;
        out.get_ref().sync_all()
    }
}

// Seeded FNV-1a for accidental damage, never an authenticity check.
pub(crate) fn checksum(seed: u64, bytes: &[u8]) -> u64 {
    bytes.iter().fold(0xcbf29ce484222325 ^ seed, |h, &b| {
        (h ^ u64::from(b)).wrapping_mul(0x100000001b3)
    })
}

pub struct Snapshot {
    file: File,
    layout: Layout,
}

impl Snapshot {
    pub fn open(path: &Path, layout: Layout) -> io::Result<Self> {
        let mut file = File::open(path)?;
        let mut header = [0; HEADER];
        file.read_exact(&mut header)?;
        if header != layout.header()? || file.metadata()?.len() != layout.file_bytes() {
            return Err(Error::new(
                ErrorKind::InvalidData,
                "wrong snapshot version, generation, header or length",
            ));
        }
        Ok(Self { file, layout })
    }

    pub(crate) fn seal(&self, key: Key, page: &Page) -> io::Result<u64> {
        self.layout.check(key, page)
    }

    pub fn read(&self, key: Key) -> io::Result<Page> {
        let offset = HEADER as u64 + self.layout.index(key)? * RECORD as u64;
        let mut record = [0; RECORD];
        read_at(&self.file, &mut record, offset)?;
        let (bytes, stored) = record.split_at(PAGE);
        if self.layout.check(key, bytes)?.to_le_bytes() != stored {
            return Err(Error::new(
                ErrorKind::InvalidData,
                format!("checksum mismatch at {key:?}"),
            ));
        }
        Ok(bytes.try_into().unwrap())
    }
}

#[cfg(unix)]
pub(crate) fn read_at(file: &File, bytes: &mut [u8], offset: u64) -> io::Result<()> {
    use std::os::unix::fs::FileExt;
    file.read_exact_at(bytes, offset)
}
#[cfg(windows)]
pub(crate) fn read_at(file: &File, mut bytes: &mut [u8], mut offset: u64) -> io::Result<()> {
    use std::os::windows::fs::FileExt;
    while !bytes.is_empty() {
        match file.seek_read(bytes, offset) {
            Ok(0) => return Err(Error::from(ErrorKind::UnexpectedEof)),
            Ok(n) => {
                bytes = &mut bytes[n..];
                offset += n as u64;
            }
            Err(e) if e.kind() == ErrorKind::Interrupted => continue,
            Err(e) => return Err(e),
        }
    }
    Ok(())
}

#[cfg(test)]
mod tests {
    use super::*;
    use std::io::{Seek, SeekFrom};

    #[test]
    fn exact_reopen_damage_and_truncation() {
        let path = std::env::temp_dir().join(format!(
            "andar-pages-{}-{:?}",
            std::process::id(),
            std::time::SystemTime::now()
                .duration_since(std::time::UNIX_EPOCH)
                .unwrap()
                .as_nanos()
        ));
        let layout = Layout {
            generation: 77,
            half: 4,
        };
        let payload = |k: Key| Ok([(k.dataset * 10 + k.block) as u8; PAGE]);
        layout.create(&path, payload).unwrap();
        assert!(layout.create(&path, payload).is_err());
        assert!(
            Snapshot::open(
                &path,
                Layout {
                    generation: 78,
                    ..layout
                }
            )
            .is_err()
        );
        let first = layout.keys().next().unwrap();
        for _ in 0..2 {
            let source = Snapshot::open(&path, layout).unwrap();
            for key in layout.keys() {
                assert_eq!(source.read(key).unwrap(), payload(key).unwrap());
            }
            assert!(source.read(Key { block: 4, ..first }).is_err());
            assert!(
                source
                    .read(Key {
                        relation: 2,
                        ..first
                    })
                    .is_err()
            );
        }
        let mut file = File::options().write(true).open(&path).unwrap();
        file.seek(SeekFrom::Start(HEADER as u64 + 100)).unwrap();
        file.write_all(&[255]).unwrap();
        let reader = Snapshot::open(&path, layout).unwrap();
        let error = reader.read(first).unwrap_err();
        assert_eq!(error.kind(), ErrorKind::InvalidData);
        assert!(error.to_string().contains("checksum mismatch"));
        file.rewind().unwrap();
        file.write_all(b"ANDARP02").unwrap();
        assert!(Snapshot::open(&path, layout).is_err());
        file.rewind().unwrap();
        file.write_all(&layout.header().unwrap()).unwrap();
        file.set_len(layout.file_bytes() - 1).unwrap();
        assert!(Snapshot::open(&path, layout).is_err());
        assert_eq!(
            reader
                .read(layout.keys().last().unwrap())
                .unwrap_err()
                .kind(),
            ErrorKind::UnexpectedEof
        );
        drop(reader);
        drop(file);
        std::fs::remove_file(path).unwrap();
    }
}
