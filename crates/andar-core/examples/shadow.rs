//! Offline range responder for the private frozen-export harness.
//! One inherited byte stream and one immutable generation. No listener.
#![forbid(unsafe_code)]
use andar_core::{
    PAGE,
    cache::Policy,
    reader::Reader,
    store::{Layout, Snapshot},
};
use std::io::{self, Error, Read, Write};
use std::path::Path;

const FRAME: usize = 32;
const MAX_PAGES: u32 = 16;
const STALE: u32 = 1;
const INELIGIBLE: u32 = 2;
const FAILED: u32 = 3;

fn serve(
    mut input: impl Read,
    mut output: impl Write,
    generation: u64,
    pages: u32,
    mut read: impl FnMut(u32) -> io::Result<[u8; PAGE]>,
) -> io::Result<()> {
    let mut data = Vec::with_capacity(MAX_PAGES as usize * PAGE);
    let mut header = [0; FRAME];
    for sequence in 1..=u64::MAX {
        // EOF is valid between frames only.
        if input.read(&mut header[..1])? == 0 {
            return Ok(());
        }
        input.read_exact(&mut header[1..])?;
        if &header[..4] != b"ADR1"
            || header[4..12] != sequence.to_le_bytes()
            || header[28..] != [0; 4]
        {
            return Err(Error::other("invalid request"));
        }
        let start = u32::from_le_bytes(header[20..24].try_into().unwrap());
        let count = u32::from_le_bytes(header[24..28].try_into().unwrap());
        data.clear();
        let mut status = 0;
        if header[12..20] != generation.to_le_bytes() {
            status = STALE;
        } else if !(1..=MAX_PAGES).contains(&count)
            || start.checked_add(count).is_none_or(|end| end > pages)
        {
            status = INELIGIBLE;
        } else {
            for index in start..start + count {
                match read(index) {
                    Ok(page) => data.extend_from_slice(&page),
                    Err(_) => {
                        status = FAILED;
                        data.clear();
                        break;
                    }
                }
            }
        }
        header[28..].copy_from_slice(&status.to_le_bytes());
        output.write_all(&header)?;
        output.write_all(&data)?;
        output.flush()?;
    }
    Err(Error::other("sequence exhausted"))
}

fn main() -> io::Result<()> {
    let mut args = std::env::args().skip(1);
    let generation = args
        .next()
        .and_then(|s| s.parse().ok())
        .ok_or_else(|| Error::other("generation"))?;
    let pages: u32 = args
        .next()
        .and_then(|s| s.parse().ok())
        .ok_or_else(|| Error::other("pages"))?;
    if !(1..=8192).contains(&pages) || args.next().is_some() {
        return Err(Error::other("expected generation and page count"));
    }
    let layout = Layout {
        generation,
        half: pages.div_ceil(2),
    };
    let keys: Vec<_> = layout.keys().take(pages as usize).collect();
    let reader = Reader::new(
        Snapshot::open(Path::new("frozen.v1"), layout)?,
        Policy::Lru,
        4 << 20,
    )?;
    serve(
        io::stdin().lock(),
        io::stdout().lock(),
        generation,
        pages,
        |index| reader.read(keys[index as usize]).map(|(page, _)| page),
    )
}

#[cfg(test)]
mod tests {
    use super::*;
    fn frame(seq: u64, generation: u64, start: u32, count: u32) -> Vec<u8> {
        let mut data = b"ADR1".to_vec();
        data.extend(seq.to_le_bytes());
        data.extend(generation.to_le_bytes());
        data.extend(start.to_le_bytes());
        data.extend(count.to_le_bytes());
        data.extend(0u32.to_le_bytes());
        data
    }

    #[test]
    fn replies_are_bounded_and_only_complete_ranges_leave_the_reader() {
        let mut request = Vec::new();
        for (i, (generation, start, count)) in [
            (2, 0, 1),
            (3, 1, 0),
            (3, u32::MAX, 1),
            (3, 0, 17),
            (3, 3, 2),
            (3, 1, 2),
            (3, 0, 2),
        ]
        .into_iter()
        .enumerate()
        {
            request.extend(frame(i as u64 + 1, generation, start, count));
        }
        let mut out = Vec::new();
        let mut reads = Vec::new();
        serve(&request[..], &mut out, 3, 4, |i| {
            reads.push(i);
            if i == 2 {
                Err(Error::other("read failed"))
            } else {
                Ok([i as u8; PAGE])
            }
        })
        .unwrap();
        assert_eq!(reads, [1, 2, 0, 1]);
        assert_eq!(out.len(), 7 * FRAME + 2 * PAGE);
        for (i, status) in [
            STALE, INELIGIBLE, INELIGIBLE, INELIGIBLE, INELIGIBLE, FAILED, 0,
        ]
        .into_iter()
        .enumerate()
        {
            let at = i * FRAME;
            assert_eq!(out[at..at + 28], request[at..at + 28]);
            assert_eq!(out[at + 28..at + FRAME], status.to_le_bytes());
        }
        assert_eq!(out[7 * FRAME..7 * FRAME + PAGE], [0; PAGE]);
        assert_eq!(out[7 * FRAME + PAGE..], [1; PAGE]);
    }

    #[test]
    fn fail_closed_on_truncation_or_invalid_framing() {
        let valid = frame(1, 3, 0, 1);
        for n in 1..FRAME {
            assert!(serve(&valid[..n], io::sink(), 3, 1, |_| unreachable!()).is_err());
        }
        for pos in [0, 4, 28] {
            let mut bad = valid.clone();
            bad[pos] ^= 1;
            assert!(serve(&bad[..], io::sink(), 3, 1, |_| unreachable!()).is_err());
        }
        assert!(
            serve(
                &[valid.clone(), valid].concat()[..],
                io::sink(),
                3,
                1,
                |_| Ok([0; PAGE])
            )
            .is_err()
        );
    }
}
