//! Single trusted, fixed-length, local shared mapping for this short-lived child.
//! No path reuse, truncation or non-atomic access until every child exits.
use super::Arena;
use std::fs::File;
const LEN: usize = size_of::<Arena>();

pub(super) fn open(file: &File) -> &Arena {
    assert_eq!(file.metadata().unwrap().len(), LEN as u64);
    let ptr = map(file);
    assert!(!ptr.is_null() && ptr.is_aligned());
    // SAFETY: the OS returned LEN live, page-aligned shared bytes until exit.
    // Arena contains only aligned, interior-mutable atomic integers (all bit
    // patterns valid). No exclusive references. The caller owns the file and
    // ensures a homogeneous ABI and size for the entire generation.
    unsafe { &*ptr }
}

#[cfg(unix)]
fn map(file: &File) -> *const Arena {
    use std::{ffi::c_void, os::fd::AsRawFd};
    unsafe extern "C" {
        fn mmap(p: *mut c_void, n: usize, prot: i32, flags: i32, fd: i32, off: i64) -> *mut c_void;
    }
    // SAFETY: live descriptor, offset zero, PROT_READ | PROT_WRITE, MAP_SHARED.
    let p = unsafe { mmap(std::ptr::null_mut(), LEN, 3, 1, file.as_raw_fd(), 0) };
    assert_ne!(p as isize, -1);
    p.cast()
}

#[cfg(windows)]
fn map(file: &File) -> *const Arena {
    use std::{ffi::c_void, os::windows::io::AsRawHandle};
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn CreateFileMappingW(
            h: *mut c_void,
            attr: usize,
            prot: u32,
            hi: u32,
            lo: u32,
            name: usize,
        ) -> isize;
        fn MapViewOfFile(h: isize, access: u32, hi: u32, lo: u32, len: usize) -> *const Arena;
        fn CloseHandle(h: isize) -> i32;
    }
    // SAFETY: live file, unnamed PAGE_READWRITE section of the current
    // length. FILE_MAP_WRITE view retains its own reference until exit.
    unsafe {
        let h = CreateFileMappingW(file.as_raw_handle(), 0, 4, 0, 0, 0);
        assert_ne!(h, 0);
        let view = MapViewOfFile(h, 2, 0, 0, LEN);
        assert_ne!(CloseHandle(h), 0);
        view
    }
}

#[cfg(windows)]
pub(super) fn now() -> u64 {
    use std::sync::OnceLock;
    #[link(name = "kernel32")]
    unsafe extern "system" {
        fn QueryPerformanceCounter(value: *mut i64) -> i32;
        fn QueryPerformanceFrequency(value: *mut i64) -> i32;
    }
    static FREQ: OnceLock<u128> = OnceLock::new();
    let mut t = 0;
    // SAFETY: each call writes one aligned signed 64-bit integer.
    unsafe {
        let f = FREQ.get_or_init(|| {
            assert_ne!(QueryPerformanceFrequency(&mut t), 0);
            assert!(t > 0);
            t as u128
        });
        assert_ne!(QueryPerformanceCounter(&mut t), 0);
        (t as u128 * 1_000_000_000 / f) as u64
    }
}

#[cfg(unix)]
pub(super) fn now() -> u64 {
    use std::ffi::c_long;
    unsafe extern "C" {
        fn clock_gettime(id: i32, ts: *mut [c_long; 2]) -> i32;
    }
    let mut ts = [0; 2];
    let monotonic = if cfg!(target_os = "macos") { 6 } else { 1 };
    // SAFETY: two consecutive longs match timespec on the tested LP64 ABIs.
    assert_eq!(size_of::<c_long>(), 8);
    assert_eq!(unsafe { clock_gettime(monotonic, &mut ts) }, 0);
    ts[0] as u64 * 1_000_000_000 + ts[1] as u64
}
