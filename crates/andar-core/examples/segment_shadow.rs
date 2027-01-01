//! Offline only. Import sorted, named pages from a closed synthetic export.
//! Return a complete range or a rejection, never a partial payload.
use andar_core::{
    PAGE,
    segments::{self, Address, Snapshot, Version},
};
use std::{
    io::{self, Error, Read, Write},
    path::Path,
};

fn u32le(input: &mut impl Read) -> io::Result<u32> {
    let mut bytes = [0; 4];
    input.read_exact(&mut bytes)?;
    Ok(u32::from_le_bytes(bytes))
}
fn version(input: &mut impl Read) -> io::Result<Version> {
    let mut pair = [0; 16];
    input.read_exact(&mut pair)?;
    Ok(Version {
        cluster: u64::from_le_bytes(pair[..8].try_into().unwrap()),
        generation: u64::from_le_bytes(pair[8..].try_into().unwrap()),
    })
}
fn address(input: &mut impl Read) -> io::Result<Address> {
    Ok(Address {
        tablespace: u32le(input)?,
        database: u32le(input)?,
        relation: u32le(input)?,
        fork: u32le(input)?,
        block: u32le(input)?,
    })
}

fn main() -> io::Result<()> {
    let root = Path::new(".");
    let mut input = io::stdin().lock();
    let mut out = io::stdout().lock();
    let mut magic = [0; 4];
    input.read_exact(&mut magic)?;
    if &magic != b"ADS2" {
        return Err(Error::other("protocol"));
    }
    let id = version(&mut input)?;
    let n = u32le(&mut input)?;
    if !(1..=8192).contains(&n) {
        return Err(Error::other("fixture bounds"));
    }
    let keys = (0..n)
        .map(|_| address(&mut input))
        .collect::<io::Result<Vec<_>>>()?;
    segments::stage(root, id, 32, &keys, |_| {
        let mut page = [0; PAGE];
        input.read_exact(&mut page)?;
        Ok(page)
    })?;
    let original = segments::publish(root, id, None)?;
    // Reuse a physical address, then restore the original immutable bytes.
    // The old request must still be rejected after the rollback.
    let other = Version {
        generation: id.generation ^ 1,
        ..id
    };
    segments::stage(root, other, 32, &keys[..1], |_| Ok([0; PAGE]))?;
    let changed = segments::publish(root, other, Some(original))?;
    let active = segments::publish(root, id, Some(changed))?;
    let reader = Snapshot::pin(root, active)?;
    let requests = u32le(&mut input)?;
    if requests > 16384 {
        return Err(Error::other("request bounds"));
    }
    let mut remaining = 2048 * PAGE;
    for sequence in 1..=requests {
        let expected = version(&mut input)?;
        let mut epoch = [0; 8];
        input.read_exact(&mut epoch)?;
        let start = address(&mut input)?;
        let count = u32le(&mut input)? as usize;
        let stale = expected != active.version || u64::from_le_bytes(epoch) != active.epoch;
        let (status, bytes) = if stale {
            (1u32, vec![])
        } else {
            match reader.read(start, count) {
                Ok(range) => (0, range.bytes),
                Err(e) if e.kind() == io::ErrorKind::InvalidInput => (2, vec![]),
                Err(_) => (3, vec![]),
            }
        };
        remaining = remaining
            .checked_sub(bytes.len())
            .ok_or_else(|| Error::other("reply budget"))?;
        out.write_all(&sequence.to_le_bytes())?;
        out.write_all(&active.version.cluster.to_le_bytes())?;
        out.write_all(&active.version.generation.to_le_bytes())?;
        out.write_all(&active.epoch.to_le_bytes())?;
        out.write_all(&status.to_le_bytes())?;
        out.write_all(&(bytes.len() as u32).to_le_bytes())?;
        out.write_all(&bytes)?;
    }
    if input.read(&mut [0])? != 0 {
        return Err(Error::other("trailing bytes"));
    }
    out.flush()
}
