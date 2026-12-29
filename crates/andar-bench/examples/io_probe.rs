//! Isolated 5c probe. The production v1 reader remains buffered.
#![forbid(unsafe_code)]
use andar_core::{
    Key, PAGE,
    store::{Layout, Page, Snapshot},
};
use std::{io, path::Path};

const LAYOUT: Layout = Layout {
    generation: 59001,
    half: 4096,
};
fn payload(key: Key) -> Page {
    let mut page = [0; PAGE];
    let mut x = ((key.dataset as u64) << 32) | key.block as u64;
    for chunk in page.as_chunks_mut::<8>().0 {
        x = x.wrapping_mul(6364136223846793005).wrapping_add(1);
        chunk.copy_from_slice(&x.to_le_bytes());
    }
    page
}

fn create() -> io::Result<()> {
    let path = Path::new("fixture");
    LAYOUT.create(path, |key| Ok(payload(key)))?;
    let file = Snapshot::open(path, LAYOUT)?;
    for key in LAYOUT.keys() {
        assert_eq!(file.read(key)?, payload(key));
    }
    Ok(())
}

#[cfg(target_os = "linux")]
mod linux {
    use super::*;
    use serde_json::json;
    use std::{
        fs::{self, File},
        os::unix::fs::{FileExt, OpenOptionsExt},
        thread,
    };

    const COUNT: usize = 8192;
    const ALIGN: usize = 4096;
    const RECORD: usize = PAGE + 8;
    const CG: &str = "/sys/fs/cgroup/";
    #[repr(align(4096))]
    struct Buffer([u8; ALIGN * 4]);

    fn checksum(seed: u64, bytes: &[u8]) -> u64 {
        bytes.iter().fold(0xcbf29ce484222325 ^ seed, |h, b| {
            (h ^ u64::from(*b)).wrapping_mul(0x100000001b3)
        })
    }

    fn envelope(index: usize, width: usize) -> (usize, usize, usize) {
        let start = 32 + index * RECORD;
        let delta = start % width;
        (
            start - delta,
            delta,
            (delta + RECORD).next_multiple_of(width),
        )
    }

    fn pass(
        file: &File,
        depth: usize,
        seed: usize,
        stride: usize,
        width: usize,
    ) -> io::Result<usize> {
        thread::scope(|scope| {
            let jobs: Vec<_> = (0..depth)
                .map(|lane| {
                    scope.spawn(move || {
                        let mut buf = Buffer([0; ALIGN * 4]);
                        let mut requested = 0;
                        for i in (lane..COUNT).step_by(depth) {
                            let index = (seed + i * stride) % COUNT;
                            let (offset, start, len) = envelope(index, width);
                            let n = file.read_at(&mut buf.0[..len], offset as u64)?;
                            assert_eq!(n, len.min(LAYOUT.file_bytes() as usize - offset));
                            let record = &buf.0[start..start + RECORD];
                            let key = Key {
                                dataset: (index / 4096 + 1) as u32,
                                relation: 1,
                                block: (index % 4096) as u32,
                            };
                            let (data, check) = record.split_at(PAGE);
                            let tag = checksum(LAYOUT.generation, &(index as u64).to_le_bytes());
                            if data != payload(key) || check != checksum(tag, data).to_le_bytes() {
                                return Err(io::Error::other("incorrect record"));
                            }
                            requested += len;
                        }
                        Ok(requested)
                    })
                })
                .collect();
            jobs.into_iter().map(|j| j.join().unwrap()).sum()
        })
    }

    fn counters(dev: &str) -> [Option<u64>; 2] {
        let process = fs::read_to_string("/proc/self/io").ok().and_then(|s| {
            s.lines()
                .find_map(|line| line.strip_prefix("read_bytes: ")?.parse().ok())
        });
        let guest = fs::read_to_string(format!("{CG}io.stat"))
            .ok()
            .and_then(|s| {
                s.lines().find_map(|line| {
                    let mut parts = line.split_whitespace();
                    if parts.next()? != dev {
                        return None;
                    }
                    parts.find_map(|p| p.strip_prefix("rbytes=")?.parse().ok())
                })
            });
        [process, guest]
    }

    pub fn run(narrow: bool) -> io::Result<()> {
        let result = std::process::Command::new("./geometry").output()?;
        assert!(result.status.success());
        let meta = String::from_utf8(result.stdout).unwrap();
        let fields: Vec<_> = meta.split_whitespace().collect();
        let flags: i32 = fields[3].parse().unwrap();
        let reference = File::open("fixture")?;
        let direct = if flags != 0 {
            Some(
                File::options()
                    .read(true)
                    .custom_flags(flags)
                    .open("fixture")?,
            )
        } else {
            None
        };
        println!(
            "{}",
            json!({"dev":fields[0],"memory":fields[1],"offset":fields[2],"direct":direct.is_some()})
        );
        if narrow && (direct.is_none() || fields[1..3] != ["4", "512"]) {
            return Err(io::Error::other("unsupported direct width"));
        }
        let first = if narrow { 59100 } else { 59000 };
        for depth in [1, 16] {
            for stride in [1, 4051] {
                for seed in first..=first + 5 {
                    if seed != first && direct.is_none() {
                        continue;
                    }
                    for side in 0..2 {
                        let candidate = seed != first && side == seed % 2;
                        let use_direct = narrow || candidate;
                        let width = if narrow && candidate { 512 } else { ALIGN };
                        let source = if use_direct {
                            direct.as_ref().unwrap()
                        } else {
                            &reference
                        };
                        pass(&reference, depth, seed, stride, ALIGN)?;
                        let before = counters(fields[0]);
                        let requested = pass(source, depth, seed, stride, width)?;
                        let after = counters(fields[0]);
                        println!(
                            "{}",
                            json!({"depth":depth,"stride":stride,"seed":seed,"direct":use_direct,
                            "requested":requested,"before":before,"after":after})
                        );
                    }
                }
            }
        }
        Ok(())
    }

    #[test]
    fn exact_geometry() {
        for width in [ALIGN, 512] {
            let mut bytes = 0;
            for i in 0..COUNT {
                let (base, delta, len) = envelope(i, width);
                assert_eq!(base + delta, 32 + i * RECORD);
                assert_eq!((base % width, len % width), (0, 0));
                assert!(len <= 4 * ALIGN && delta + RECORD <= len);
                bytes += len;
            }
            assert_eq!(bytes, COUNT * (PAGE + width));
        }
    }
}

fn main() -> io::Result<()> {
    create()?;
    let action = std::env::args().nth(1);
    if matches!(action.as_deref(), Some("measure" | "width")) {
        #[cfg(target_os = "linux")]
        return linux::run(action.as_deref() == Some("width"));
        #[cfg(not(target_os = "linux"))]
        return Err(io::Error::other("Linux required"));
    }
    Ok(())
}
