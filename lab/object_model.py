"""Virtual object reads. All event times are integer microseconds."""
from collections import OrderedDict, deque
from dataclasses import dataclass, replace
from heapq import heappop, heappush, merge
from itertools import chain, count, groupby
from typing import NamedTuple

from .evidence import require

PAGE = 8192
MIB = 1 << 20
SECOND = 1_000_000
START, STOP, END = 15*SECOND, 23*SECOND, 43*SECOND
DEADLINE = 2*SECOND
MASK = (1 << 64)-1
FAULTS = ("delayed", "truncated", "corrupt", "missing", "stale")


@dataclass(frozen=True)
class Profile:
    databases: int = 100
    depth: int = 16
    ms: int = 25
    mib_s: int = 64
    cache_mib: int = 16
    workload: str = "mixed"
    fault_pct: int = 0
    retries: int = 1

    @property
    def slots(self):
        return self.cache_mib*MIB//(PAGE+64)


class Arm(NamedTuple):
    name: str
    pages: int
    bypass: bool = False
    prefer: bool = False


ALONE = Arm("alone", 0)
POINT = Arm("point", 1)
RANGE = Arm("range", 16)
BYPASS = Arm("bypass", 16, True)
PREFER = Arm("prefer", 16, True, True)


def profiles():
    base = Profile()
    for n in (10, 100, 1000):
        for d in (1, 16):
            yield f"db{n}-d{d}", replace(base, databases=n, depth=d)
    for field, values in (("workload", ("shift", "uniform", "repeat", "sparse")),
                          ("ms", (5, 10, 50, 100)), ("mib_s", (16, 256)),
                          ("depth", (4,)), ("cache_mib", (0, 8, 32))):
        for v in values:
            yield f"{field}-{v}", replace(base, **{field: v})
    for pct, retries in ((1, 1), (5, 1), (5, 0), (5, 2)):
        yield f"fault-{pct}-r{retries}", replace(base, fault_pct=pct, retries=retries)


def arms(profile):
    variants = [ALONE, POINT, RANGE, BYPASS, PREFER]
    if profile in (Profile(), Profile(workload="sparse")):
        variants.extend(Arm(f"range-{kb}", kb//8) for kb in (32, 512, 1024))
    return variants


def mix(x):
    x = (x + 0x9E3779B97F4A7C15) & MASK
    x = ((x ^ (x >> 30))*0xBF58476D1CE4E5B9) & MASK
    x = ((x ^ (x >> 27))*0x94D049BB133111EB) & MASK
    return x ^ (x >> 31)


def tenant(profile, seed, role):
    return (seed-51001+role) % profile.databases


def lookups(profile, seed):
    sizes = (32, 128, 256, 512, 16)
    idle = 0
    for i in range(END//1000):
        r = i % 20
        if r < 8:
            role = 0
        elif r < 12:
            role = 1
        elif r < 15:
            role = 2
        elif r < 17:
            role = 3
        elif r == 17:
            role = 4 if i < 1000 or i >= 19000 else 0
        else:
            role = 5 + idle % (profile.databases-5)
            idle += 1
        x = mix((seed << 32) + i)
        if profile.workload == "uniform":
            block = x % 4096
        elif x % 10 == 0:
            block = 4096 + mix(x) % 4096
        else:
            block = mix(x) % (sizes[role] if role < 5 else 8)
            if profile.workload == "shift" and i >= START//1000:
                block += 1024
        yield i*1000, (tenant(profile, seed, role), 0, block)


def report(profile, seed):
    owner = tenant(profile, seed, 5)
    for burst in range(32):
        for j in range(128):
            block = burst*128+j
            if profile.workload == "repeat":
                block %= 1024
            if profile.workload == "sparse":
                block *= 8
            yield START+burst*250000, (owner, 1, block)


class Answer(NamedTuple):
    arrival: int
    finish: int
    db: int
    hit: bool
    reread: bool
    ok: bool


@dataclass
class Fetch:
    arrival: int
    base: tuple
    pages: int
    keys: list
    attempt: int = 0
    ready: int = 0


def fault(profile, seed, job):
    if not profile.fault_pct:
        return None
    db, relation, block = job.base
    x = mix(seed ^ mix((db << 40) + (relation << 32) + block))
    x = mix(x ^ mix(job.arrival) ^ mix(job.pages << 8 | job.attempt))
    return FAULTS[mix(x) % len(FAULTS)] if x % 100 < profile.fault_pct else None


def price(gets, transferred, fee=1000):
    require(transferred % 1024 == 0, "partial KiB")
    return gets*fee + transferred//1024*10


class Model:
    def __init__(self, profile, seed, arm):
        self.p, self.seed, self.arm = profile, seed, arm
        self.cache = OrderedDict()
        self.pending = {}
        self.seen = set()
        self.queues = [deque(), deque()]
        self.events = []
        self.serial = count()
        self.busy = self.link = self.streak = 0
        self.failed_pages = self.gets = self.retries = self.transferred = self.useful = 0
        self.queue_us = self.link_wait_us = self.followers = 0
        self.faults = dict.fromkeys(FAULTS, 0)
        self.answers = [[], []]

    def _event(self, at, kind, job, error):
        heappush(self.events, (at, kind, next(self.serial), job, error))

    def _submit(self, now, keys, pages):
        groups = {}
        for key in keys:
            db, relation, block = key
            if key in self.cache:
                self.cache.move_to_end(key)
                self.answers[relation].append(Answer(now, now+50, db, True, False, True))
            elif key in self.pending:
                self.pending[key].append((now, False))
                self.followers += 1
            else:
                self.pending[key] = [(now, key in self.seen)]
                self.seen.add(key)
                base = db, relation, block//pages*pages
                groups.setdefault(base, []).append(key)
        for base, batch in groups.items():
            queue = base[1] if self.arm.prefer else 0
            self.queues[queue].append(Fetch(now, base, pages, batch, ready=now))

    def _dispatch(self, now):
        points, scans = self.queues
        while self.busy < self.p.depth and (points or scans):
            if scans and (not points or self.streak >= 8):
                job = scans.popleft()
                self.streak = 0
            else:
                job = points.popleft()
                self.streak = self.streak+1 if scans else 0
            self.gets += 1
            self.busy += 1
            self.queue_us += now - job.ready
            require(self.gets <= 150000, "GET ceiling")
            require(price(self.gets, self.transferred) <= 200000000, "price ceiling")
            error = fault(self.p, self.seed, job)
            if error == "delayed":
                self._event(now+DEADLINE, 0, job, error)
            else:
                self._event(now+self.p.ms*1000, 1, job, error)

    def _transfer(self, now, job, error):
        size = job.pages*PAGE
        if error == "truncated":
            size //= 2
        elif error == "missing":
            size = 0
        self.transferred += size
        require(self.transferred <= 2*1024*MIB and price(self.gets, self.transferred) <= 200000000,
                "transfer ceiling")
        finish = now
        if size:
            start = max(now, self.link)
            self.link_wait_us += start-now
            speed = self.p.mib_s*MIB
            self.link = finish = start + (size*SECOND+speed-1)//speed
        # The frozen matrix bounds any non-injected transfer by 16 MiB / 16 MiB/s.
        require(finish+50-now+self.p.ms*1000 <= DEADLINE, "unsupported deadline")
        self._event(finish+50, 0, job, error)

    def _complete(self, now, job, error):
        self.busy -= 1
        if error:
            self.faults[error] += 1
            if job.attempt < self.p.retries:
                self.retries += 1
                job.attempt += 1
                job.ready = now
                self.queues[job.base[1] if self.arm.prefer else 0].append(job)
                return
        for key in job.keys:
            db, relation, _ = key
            if not error:
                self.useful += PAGE
                if self.p.slots and not (self.arm.bypass and relation):
                    self.cache[key] = None
                    if len(self.cache) > self.p.slots:
                        self.cache.popitem(last=False)
            else:
                self.failed_pages += 1
            for arrival, reread in self.pending.pop(key):
                self.answers[relation].append(Answer(arrival, now, db, False, reread, not error))

    def run(self, points, scans):
        # At a tie, finish existing operations before admitting a burst.
        stream = merge(points, scans, key=lambda x: x[0])
        for now, entries in groupby(stream, key=lambda x: x[0]):
            self._advance(now)
            batch = [[], []]
            for _, key in entries:
                batch[key[1]].append(key)
            for keys, pages in zip(batch, (1, self.arm.pages)):
                if keys:
                    require(pages > 0, "unexpected report")
                    self._submit(now, keys, pages)
            self._dispatch(now)
        self._advance(None)
        require(not self.pending and not self.busy and not any(self.queues), "undrained")
        require(self.useful <= self.transferred, "useful bytes")
        misses = sum(not a.hit for a in chain(*self.answers))
        require(misses-self.followers == self.useful//PAGE+self.failed_pages, "accounting")
        return self

    def _advance(self, through):
        while self.events and (through is None or self.events[0][0] <= through):
            now, kind, _, job, error = heappop(self.events)
            if kind:
                self._transfer(now, job, error)
            else:
                self._complete(now, job, error)
                self._dispatch(now)
