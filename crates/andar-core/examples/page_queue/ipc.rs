//! Offline process experiment only. Each run has exactly two role processes.
//! An independent supervisor owns their handles and decides whether to seal.
#[path = "assist.rs"]
mod assist;
#[path = "continuous.rs"]
mod continuous;
#[path = "map.rs"]
mod map;
#[path = "reference.rs"]
mod reference;
use super::{load, scheduled::owner};
use andar_core::PAGE;
use continuous::{GAP, RATE, Window, last_due};
use std::{
    fs::OpenOptions,
    io::Write,
    sync::atomic::{AtomicU64 as A, Ordering::*},
    thread,
    time::Duration,
};

const COUNT: usize = 2048;
const SIZE: usize = 512;
const WORDS: usize = PAGE / 8;
// Finite diagnostic only. Both roles share the original monotonic epoch.
const CUT: usize = COUNT / 2;
const RESUME: u64 = CUT as u64 * GAP + 8_000_000;
const READY: u64 = 1;
const FULL: u64 = 2;
const DONE: u64 = 3;
const CLOSED: u64 = 1 << 63;
const SEALED: u64 = 1 << 62;
#[repr(C, align(128))]
struct Line(A);
#[repr(C, align(128))]
struct Offer {
    state: A,
    epoch: A,
    seq: A,
    writer: A,
    width: A,
    pages: [A; 16],
}
#[repr(C)]
struct Arena {
    epoch: Line,
    gate: Line,
    arrivals: Line,
    start: Line,
    finished: Line,
    used: Line,
    peak: Line,
    config: [A; 7],
    limit: A,
    owners: [A; SIZE],
    entries: [Offer; COUNT],
    data: [[A; WORDS]; SIZE],
}
const META: usize = size_of::<Arena>() - SIZE * PAGE;
const _: () = assert!(META <= 1 << 20 && size_of::<A>() == 8);

// The ticket stays owned until every comparison has completed. Each
// accumulator is monotone: no mismatching bit can be cancelled later.
fn different(page: &[A; WORDS], header: u64, fill: u64) -> bool {
    const N: usize = 16;
    let mut diff = [0u64; N];
    diff[0] = page[0].load(Relaxed) ^ header;
    diff[1] = page[1].load(Relaxed) ^ fill;
    let (groups, tail) = page[2..].as_chunks::<N>();
    for group in groups {
        for k in 0..N {
            diff[k] |= group[k].load(Relaxed) ^ fill;
        }
    }
    let mut bits = diff.into_iter().fold(0, |a, b| a | b);
    for word in tail {
        bits |= word.load(Relaxed) ^ fill;
    }
    bits != 0
}

struct Run<'a> {
    mem: &'a Arena,
    epoch: u64,
    depth: usize,
    lanes: usize,
    gap: u64,
    seed: usize,
    mode: &'a str,
    light: bool,
    fault: &'a str,
    fixture: Vec<(usize, u64)>,
    count: usize,
    late: Vec<A>,
    trial: Option<assist::Trial>,
}
impl Run<'_> {
    fn wait(&self, ready: impl Fn() -> bool) {
        while !ready() {
            if self.mem.gate.0.load(Acquire) & CLOSED != 0 {
                std::process::exit(76)
            }
            std::hint::spin_loop();
        }
    }
    fn start(&self) -> impl Fn() -> u64 + use<> {
        let m = self.mem;
        if m.arrivals.0.fetch_add(1, AcqRel) + 1 == (self.depth + self.lanes) as u64 {
            m.start.0.store(map::now() + 10_000_000, Release);
        }
        self.wait(|| m.start.0.load(Acquire) != 0);
        let at = m.start.0.load(Acquire);
        self.wait(|| map::now() >= at);
        move || map::now() - at
    }
    fn stop_after(&self, i: usize) {
        // Keep one drain window, without moving any deadline.
        self.mem
            .limit
            .fetch_min(((i / RATE + 2) * RATE) as u64, AcqRel);
    }
    fn width(&self, i: usize) -> usize {
        if let Some((n, _)) = self.fixture.get(i) {
            return *n;
        }
        let mut group = i / 16;
        if (1101..=1105).contains(&self.seed) {
            let row = group % 16;
            group = (row ^ (row >> 1)) + i / 256;
        }
        if self.trial.is_some() {
            let row = group % 16;
            let step = if self.seed >= 1301 { 5 } else { 3 };
            group = (row ^ (row >> 1)) + step * (i / 256) + self.seed;
        }
        1 + (i * 5 + group * (2 * self.seed + 1) + self.seed) % 16
    }
    fn pause(&self, i: usize, phase: &str) {
        if i == 0 && self.fault == phase {
            // Fault runs only. The supervisor kills us or resumes a delayed peer.
            println!("park {phase}");
            std::io::stdout().flush().unwrap();
            let mut line = String::new();
            if std::io::stdin().read_line(&mut line).unwrap() == 0
                || self.mem.gate.0.load(Acquire) & CLOSED != 0
            {
                std::process::exit(76)
            }
        }
    }
    fn release(&self, i: usize, pages: &[usize]) {
        for &p in pages {
            // Decrement before making this page visible to a new claimant.
            assert!(self.mem.used.0.fetch_sub(1, Relaxed) > 0);
            self.mem.owners[p]
                .compare_exchange(i as u64 + 1, 0, Release, Relaxed)
                .unwrap();
        }
    }
    fn produce(&self, id: usize) -> String {
        let m = self.mem;
        let mut src = vec![0; 16 * PAGE];
        let stream = self.count > COUNT;
        let mut windows = Window::allocate(self.count);
        let schedule: Vec<_> = (0..if stream { 0 } else { self.count })
            .filter(|&i| owner(i, self.depth, self.mode) == id)
            .map(|i| {
                let slot = if self.mode == "burst" { i - i % 32 } else { i };
                (i, slot as u64 * self.gap * 1000, self.width(i))
            })
            .collect();
        let mut rows = Vec::with_capacity(schedule.len());
        let now = self.start();
        let continuous = (id..if stream { self.count } else { 0 })
            .step_by(16)
            .map(|i| (i, i as u64 * GAP, self.width(i)));
        for (i, due, n) in schedule.into_iter().chain(continuous) {
            if stream && i as u64 >= m.limit.load(Acquire) {
                break;
            }
            let bytes = &mut src[..n * PAGE];
            load::pattern(bytes, id, i);
            if let Some((_, token)) = self.fixture.get(i) {
                for page in bytes.as_chunks_mut::<PAGE>().0 {
                    page[8..16].copy_from_slice(&token.to_le_bytes());
                }
            }
            if matches!(self.fault, "pace" | "pace-one" | "pace-all") {
                let left = due.saturating_sub(now());
                if left > 300_000 {
                    thread::sleep(Duration::from_nanos(left - 300_000));
                }
            }
            self.wait(|| now() >= due);
            if (i == CUT && self.fault == "pace-one")
                || ((CUT..CUT + self.depth).contains(&i) && self.fault == "pace-all")
            {
                self.wait(|| now() >= RESUME);
            }
            if let Some(trial) = self.trial
                && i == CUT + id
                && trial.delay(id) > 0
            {
                self.wait(|| now() >= CUT as u64 * self.gap * 1000 + trial.delay(id));
            }
            self.pause(i, "before");
            let issue = now();
            let mut pages = [0; 16];
            let (mut got, mut seen, mut skipped) = (0, 0, 0);
            let e = &m.entries[i % COUNT];
            let lap = (i / COUNT) as u64 * 4;
            // Each slot has a single producer and consumer across laps.
            // Never wait or steal if a previous reader is still live.
            if e.state.load(Acquire) != if lap == 0 { 0 } else { lap - 4 + DONE } {
                std::process::exit(78);
            }
            while got < n && seen < SIZE {
                let p = (i * 17 + seen) % SIZE;
                seen += 1;
                if self.trial.is_some_and(|t| t.precheck()) && m.owners[p].load(Relaxed) != 0 {
                    skipped += 1;
                    continue;
                }
                if m.owners[p]
                    .compare_exchange(0, i as u64 + 1, Acquire, Relaxed)
                    .is_ok()
                {
                    pages[got] = p;
                    got += 1;
                    let current = m.used.0.fetch_add(1, Relaxed) + 1;
                    m.peak.0.fetch_max(current, Relaxed);
                }
            }
            let held = if self.light { 0 } else { now() };
            let used = m.used.0.load(Relaxed);
            let ok = got == n;
            if ok {
                self.pause(i, "reserved");
                e.epoch.store(self.epoch, Relaxed);
                e.seq.store(i as u64, Relaxed);
                e.writer.store(id as u64, Relaxed);
                e.width.store(n as u64, Relaxed);
                for (j, &p) in pages[..n].iter().enumerate() {
                    e.pages[j].store(p as u64, Relaxed);
                    for (k, chunk) in bytes[j * PAGE..(j + 1) * PAGE]
                        .as_chunks::<8>()
                        .0
                        .iter()
                        .enumerate()
                    {
                        m.data[p][k].store(u64::from_le_bytes(*chunk), Relaxed);
                        if j == 0 && k == WORDS / 2 {
                            self.pause(i, "copy")
                        }
                    }
                }
                if i == 0 && self.fault == "bad-ref" {
                    e.pages[0].store(SIZE as u64, Relaxed);
                }
                if i == 0 && self.fault == "corrupt" {
                    m.data[pages[0]][WORDS - 1].fetch_xor(1, Relaxed);
                }
                self.pause(i, "copied");
            } else {
                self.release(i, &pages[..got]);
            }
            let sent = now();
            e.state.store(lap + if ok { READY } else { FULL }, Release);
            self.pause(i, "published");
            if stream {
                let w = &mut windows[i / RATE];
                w.add(i, n, sent, issue - due, held - issue);
                w.reservation(used, if ok { 0 } else { n });
                if !ok
                    || used >= SIZE as u64
                    || sent > last_due(i / RATE) + 5_000_000
                    || (issue - due > 1_000_000 && self.late[i / RATE].fetch_add(1, Relaxed) >= 200)
                {
                    self.stop_after(i);
                }
                continue;
            }
            rows.push((
                i,
                due,
                n,
                issue,
                held,
                sent,
                ok as u8,
                used,
                seen,
                seen - got - skipped,
                skipped,
            ));
        }
        let finish = now();
        m.finished.0.fetch_add(1, AcqRel);
        let (cpu, cycles) = load::cpu_ticks();
        if stream {
            return Window::report(
                &windows[..m.limit.load(Acquire) as usize / RATE],
                id,
                cpu,
                cycles,
            );
        }
        let mut out = format!("producer {id} {finish} {cpu} {cycles}\n");
        for (i, due, n, issue, held, sent, ok, used, seen, failed, skipped) in rows {
            use std::fmt::Write;
            writeln!(
                out,
                "offer {i} {due} {n} {issue} {held} {sent} {ok} {used} {seen} {failed} {skipped}"
            )
            .unwrap();
        }
        out
    }
    // Each lane owns disjoint producer heads. Advance only after finding
    // READY or FULL. The descriptor cannot be reused in a finite run.
    fn ready_head(&self, heads: &mut [usize], cursor: &mut usize) -> usize {
        let len = heads.len();
        loop {
            if self.mem.gate.0.load(Acquire) & CLOSED != 0 {
                std::process::exit(76)
            }
            for _ in 0..len {
                let head = &mut heads[*cursor];
                *cursor = (*cursor + 1) % len;
                let i = *head;
                if i < self.count && self.mem.entries[i].state.load(Acquire) != 0 {
                    *head += self.depth;
                    return i;
                }
            }
            std::hint::spin_loop();
        }
    }

    fn consume(&self, lane: usize) -> String {
        let m = self.mem;
        let stream = self.count > COUNT;
        let mut windows = Window::allocate(self.count);
        let mut rows = Vec::with_capacity(self.count.min(COUNT).div_ceil(self.lanes));
        let now = self.start();
        if self.mode == "stalled" {
            self.wait(|| m.finished.0.load(Acquire) == self.depth as u64);
        }
        let policy = self.fault.strip_suffix("-hold").unwrap_or(self.fault);
        let rotate = matches!(policy, "rotate" | "sixteen") && self.depth > 1;
        let mut heads: [usize; 8] = std::array::from_fn(|j| lane + 2 * j);
        let mut cursor = 0;
        for ordinal in (lane..self.count).step_by(self.lanes) {
            if ordinal == CUT && (self.fault == "hold" || self.fault.ends_with("-hold")) {
                self.wait(|| now() >= RESUME);
            }
            let i = if rotate {
                self.ready_head(&mut heads, &mut cursor)
            } else {
                ordinal
            };
            if stream && i as u64 >= m.limit.load(Acquire) {
                break;
            }
            let e = &m.entries[i % COUNT];
            let lap = (i / COUNT) as u64 * 4;
            self.wait(|| {
                e.state.load(Acquire) > lap || (stream && i as u64 >= m.limit.load(Acquire))
            });
            if stream && i as u64 >= m.limit.load(Acquire) {
                break;
            }
            if e.state.load(Acquire) == lap + FULL {
                if stream {
                    let w = &mut windows[i / RATE];
                    let n = self.width(i);
                    let end = now();
                    w.add(i, n, end, end - i as u64 * GAP, 0);
                    w.reservation(0, n);
                    e.state
                        .compare_exchange(lap + FULL, lap + DONE, Release, Relaxed)
                        .unwrap();
                }
                continue;
            }
            let got = now();
            self.pause(i, "reading");
            if self.mode == "slow" {
                thread::sleep(Duration::from_micros(100));
            }
            if self.mode == "periodic" && (i / self.lanes + 1).is_multiple_of(128) {
                thread::sleep(Duration::from_millis(2));
            }
            let id = owner(i, self.depth, self.mode);
            let n = self.width(i);
            let token = self.fixture.get(i).map(|item| item.1);
            assert_eq!(e.epoch.load(Relaxed), self.epoch);
            assert_eq!(e.seq.load(Relaxed), i as u64);
            assert_eq!(e.writer.load(Relaxed), id as u64);
            assert_eq!(e.width.load(Relaxed), n as u64);
            let mut pages = [0; 16];
            for (j, slot) in pages[..n].iter_mut().enumerate() {
                let p = e.pages[j].load(Relaxed) as usize;
                assert_eq!(m.owners[p].load(Relaxed), i as u64 + 1);
                *slot = p;
                let fill = u64::from_le_bytes([(j + 17 * id + i) as u8; 8]);
                if policy == "sixteen" {
                    if different(&m.data[p], (i * 256 + id) as u64, fill) {
                        std::process::exit(77)
                    }
                    continue;
                }
                for (k, word) in m.data[p].iter().enumerate() {
                    let want = match k {
                        0 => (i * 256 + id) as u64,
                        1 => token.unwrap_or(fill),
                        _ => fill,
                    };
                    if word.load(Relaxed) != want {
                        std::process::exit(77)
                    }
                    if j == 0 && k == WORDS / 2 {
                        self.pause(i, "compare")
                    }
                }
            }
            self.pause(i, "release");
            self.release(i, &pages[..n]);
            e.state
                .compare_exchange(lap + READY, lap + DONE, Release, Relaxed)
                .unwrap();
            let done = now();
            if stream {
                windows[i / RATE].add(i, n, done, done - i as u64 * GAP, done - got);
                if done > last_due(i / RATE) + 5_000_000 {
                    self.stop_after(i);
                }
            } else {
                rows.push((i, got, done));
            }
        }
        let (cpu, cycles) = load::cpu_ticks();
        if stream {
            return Window::report(
                &windows[..m.limit.load(Acquire) as usize / RATE],
                lane,
                cpu,
                cycles,
            );
        }
        let mut out = format!("consumer {lane} {cpu} {cycles}\n");
        for (i, got, done) in rows {
            use std::fmt::Write;
            writeln!(out, "match {i} {got} {done}").unwrap();
        }
        out
    }
}

fn refuse() -> ! {
    std::process::exit(76)
}
pub(super) fn run(args: &[String]) {
    let [path, epoch, action, rest @ ..] = args else {
        panic!("mapping epoch action")
    };
    let epoch = epoch.parse::<u64>().unwrap();
    assert!(epoch > 0);
    let init = action == "init";
    let Ok(file) = OpenOptions::new()
        .read(true)
        .write(true)
        .create_new(init)
        .open(path)
    else {
        refuse()
    };
    if init {
        file.set_len(size_of::<Arena>() as u64).unwrap();
    }
    let m = map::open(&file);
    if init {
        assert!(matches!(rest.len(), 6 | 7));
        for (slot, value) in m.config.iter().zip(rest) {
            slot.store(value.parse().unwrap(), Relaxed);
        }
        // Populate before children start. No application I/O during copy.
        for page in &m.data {
            for word in page {
                word.store(0, Relaxed);
            }
        }
        let records = m.config[6].load(Relaxed);
        m.limit.store(records, Release);
        m.epoch.0.store(epoch, Release);
        println!("{}", size_of::<Arena>());
        return;
    }
    if m.epoch.0.load(Acquire) != epoch {
        refuse()
    }
    let records = m.config[6].load(Relaxed) as usize;
    assert!(
        records <= COUNT
            || (records.is_multiple_of(RATE) && matches!(records / RATE, 2 | 300 | 900 | 3600))
    );
    let count = if records == 0 { COUNT } else { records };
    let gate = &m.gate.0;
    // Dedicated reference mappings cannot enter the page protocol.
    if m.config[3].load(Relaxed) == 800 {
        let bit = match action.as_str() {
            "ping" => 1,
            "pong" => 2,
            "local" => 4,
            _ => refuse(),
        };
        if gate.fetch_or(bit, AcqRel) & bit != 0 {
            refuse();
        }
        match bit {
            1 => reference::ping(&m.start.0, "process"),
            2 => reference::pong(&m.start.0),
            _ => reference::local(),
        }
        return;
    }
    match action.as_str() {
        "retire" => {
            if gate.fetch_or(CLOSED, AcqRel) & SEALED != 0 {
                refuse()
            }
            let held = m.owners.iter().filter(|v| v.load(Acquire) != 0).count();
            let ready = m
                .entries
                .iter()
                .filter(|e| e.state.load(Acquire) == READY)
                .count();
            println!("{held} {ready}");
        }
        "seal" | "park-seal" => {
            if action == "park-seal" {
                println!("park coordinator");
                std::io::stdout().flush().unwrap();
                thread::park();
                refuse();
            }
            if gate.load(Acquire) != 15
                || m.used.0.load(Acquire) != 0
                || m.owners.iter().any(|o| o.load(Acquire) != 0)
                || m.entries[..count.min(COUNT)]
                    .iter()
                    .enumerate()
                    .any(|(i, e)| {
                        let state = e.state.load(Acquire);
                        if count <= COUNT {
                            state != DONE && (state != FULL || m.config[3].load(Relaxed) >= 1201)
                        } else {
                            let last = m.limit.load(Acquire) as usize - 1;
                            state != ((last - i) / COUNT) as u64 * 4 + DONE
                        }
                    })
                || gate.compare_exchange(15, SEALED, AcqRel, Acquire).is_err()
            {
                refuse()
            }
            println!(
                "pool {} {} {}",
                m.peak.0.load(Acquire),
                META - size_of::<[Offer; COUNT]>(),
                size_of::<[Offer; COUNT]>()
            );
        }
        "writer" | "reader" => {
            let writing = action == "writer";
            let bit = if writing { 1 } else { 2 };
            if gate
                .try_update(AcqRel, Acquire, |v| {
                    (v & (SEALED | CLOSED | bit) == 0).then_some(v | bit)
                })
                .is_err()
            {
                refuse()
            }
            let [depth, lanes, gap, seed, mode, light] =
                std::array::from_fn(|i| m.config[i].load(Relaxed) as usize);
            assert!(
                matches!(depth, 1 | 4 | 16)
                    && matches!(lanes, 1 | 2 | 4)
                    && matches!(gap, 2 | 10 | 50 | 200)
            );
            assert!(
                matches!(seed, 900..=905 | 1001..=1010 | 1101..=1105 | 1201..=1205 | 1301..=1305)
                    && light <= 1
            );
            let trial = (seed >= 1201).then(|| {
                assert!(records == 0 && mode == 0);
                let trial = assist::Trial::parse(&rest[1], depth, lanes);
                // The finite mapping has no stream limit. Bind both roles
                // to one selection and pause profile before the start barrier.
                let key = trial.key();
                if let Err(other) = m.limit.compare_exchange(0, key, AcqRel, Acquire)
                    && other != key
                {
                    refuse()
                }
                println!(
                    "{action} {epoch} {depth} {lanes} {gap} {seed} {light} {}",
                    rest[1].replace('-', " ")
                );
                trial
            });
            let mut fixture = Vec::new();
            if records > COUNT {
                assert_eq!(
                    (depth, lanes, gap, seed, mode, light),
                    (16, 2, 50, 1105, 0, 0)
                );
                assert!(matches!(rest[0].as_str(), "pace" | "reading" | "compare"));
            } else if records > 0 {
                // Both inputs are immutable private fixtures read before pacing.
                let bytes = std::fs::read(&rest[1]).unwrap();
                assert_eq!(bytes.len(), 9 * count);
                for row in bytes.as_chunks::<9>().0 {
                    assert!((1..=16).contains(&row[0]));
                    fixture.push((
                        row[0] as usize,
                        u64::from_le_bytes(row[1..].try_into().unwrap()),
                    ));
                }
            }
            if matches!(
                rest[0].as_str(),
                "rotate"
                    | "rotate-hold"
                    | "hold"
                    | "pace-one"
                    | "pace-all"
                    | "sixteen"
                    | "sixteen-hold"
            ) {
                assert!(
                    records == 0 && lanes == 2 && matches!(depth, 1 | 16) && gap == 50 && mode == 0
                );
                assert_eq!(writing, rest[0].starts_with("pace-"));
            }
            let r = Run {
                trial,
                fixture,
                count,
                mem: m,
                epoch,
                depth,
                lanes,
                gap: gap as u64,
                seed,
                mode: ["steady", "burst", "skew", "slow", "periodic", "stalled"][mode],
                light: light == 1,
                fault: &rest[0],
                late: (0..count / RATE).map(|_| A::new(0)).collect(),
            };
            thread::scope(|s| {
                let jobs: Vec<_> = (0..if writing { depth } else { lanes })
                    .map(|i| {
                        let r = &r;
                        s.spawn(move || {
                            if writing {
                                r.produce(i)
                            } else if let Some(t) = trial {
                                r.assist(i, t)
                            } else {
                                r.consume(i)
                            }
                        })
                    })
                    .collect();
                for job in jobs {
                    print!("{}", job.join().unwrap());
                }
            });
            if gate.fetch_or(bit << 2, AcqRel) & CLOSED != 0 {
                refuse()
            }
            load::sample_rss();
        }
        _ => refuse(),
    }
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn checks_every_word_including_tail_and_header() {
        let page: [A; WORDS] = std::array::from_fn(|_| A::new(73));
        page[0].store(42, Relaxed);
        assert!(!different(&page, 42, 73));
        for word in &page {
            word.fetch_xor(1 << 63, Relaxed);
            assert!(different(&page, 42, 73));
            word.fetch_xor(1 << 63, Relaxed);
        }
    }
}
