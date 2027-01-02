"""Private continuous IPC runs and portable reconciliation of every window."""
import argparse
from functools import lru_cache
import gzip
import json
import os
from pathlib import Path
import time

from . import evidence as e, handoff as h, scheduled

CASE = ("continuous", 16, 2, 50, 1105, "steady", "pace")
RATE = 20000
SECOND = 10**9
STAGES = (2, 300, 900, 3600)


def collision():
    """Hold the very first reader across a lap. The writer must refuse reuse."""
    with h.session(CASE, 30, 2*RATE) as s:
        s.start("reader", "reading")
        s.start("writer", "pace")
        s.marker("reader", "park reading")
        e.require(s.children["writer"].wait(s.left()) == 78, "live reservation overwritten")
        s.marker("reader", "park reading")
        s.control("retire")
        e.require(s.children["reader"].wait(s.left()) == 76, "reader survived retirement")
        s.control("seal", code=76)


def capture(seconds):
    e.require(seconds in STAGES and (seconds == 2 or os.name == "nt"))
    if seconds == 2:
        collision()
    with h.session(CASE, seconds+120, seconds*RATE) as s:
        started = time.monotonic()
        for role in h.ROLES:
            s.start(role, "pace", sample=True)
        samples = []
        next_sample = 0.5
        while True:
            s.left()
            elapsed = time.monotonic()-started
            ready = 0
            for role, child in s.children.items():
                e.require(child.poll() is None, "early exit")
                size = s.log(role).stat().st_size
                e.require(size <= 64 << 20)
                if size >= 7:
                    with s.log(role).open("rb") as f:
                        f.seek(-7, 2)
                        ready += f.read().strip() == b"sample"
            if os.name == "nt" and (elapsed >= next_sample or ready == 2):
                mem = [h.memory(p) for p in s.children.values()]
                e.require(h.MAPPING+sum(x[1] for x in mem) <= 512 << 20)
                samples.append([round(elapsed*1000), mem])
                next_sample += 1
            if ready == 2:
                break
            time.sleep(.1)
        for p in s.children.values():
            p.communicate(input=b"\n", timeout=s.left())
            e.require(p.returncode == 0)
        header = s.control("seal").split()
        e.require(header[0] == "pool" and header[2:] == ["5120", "524288"])
        logs = [s.log(role).read_text(encoding="ascii") for role in h.ROLES]
        return dict(seconds=seconds, peak=int(header[1]), memory=samples, logs=logs)


@lru_cache(maxsize=128*18)
def expected(phase, stride, actor):
    # The width sequence repeats after 16 blocks of 256 offers.
    widths = [0]*16
    owners = [0]*16
    weight = pages = 0
    for i in range(actor, RATE, stride):
        _, _, n = scheduled.request(phase+i, 16, 50, 1105, "steady")
        owners[i%16] += n
        widths[n-1] += 1
        pages += n
        weight += (i+1)*n
    return pages, weight, widths, owners


def audit_row(row, w, stride, actor):
    i, first, last, count, pages, weight, end, pending, refused, peak, widths, owners, delay, other, lost, tag = row
    e.require(all(type(v) is int and v >= 0 for v in row[:10]+row[14:]+widths+owners+delay+other))
    base = w*RATE
    e.require((i, first, last, count) == (w, base+actor, base+RATE-stride+actor, RATE//stride))
    e.require((pages, weight-base*pages, widths, owners) == expected(base%4096, stride, actor),
              "different schedule")
    e.require(last*50000 <= end < (w+121)*SECOND and pending <= count and
              (end > (w+1)*SECOND) == bool(pending))
    e.require(len(delay) == len(other) == 7 and sum(delay) == sum(other) == count)
    e.require(refused <= count and refused <= lost <= min(pages, refused*16)
              and (first+1)*lost <= tag <= (last+1)*lost and peak <= 512)
    e.require(peak == 0 if stride == 2 else peak > 0 or refused == count)


def parse(text, stride, *, timed=False):
    lines = text.splitlines()
    e.require(lines and lines.pop() == "sample")
    actors = []
    ticks = cycles = 0
    for line in lines:
        if line.startswith("actor "):
            _, who, cpu, cost = line.split()
            e.require(int(who) == len(actors) < stride)
            e.require((not timed and cpu == cost == "-1") or
                      (cpu.isdecimal() and cost.isdecimal() and int(cost) > 0), "thread counters")
            ticks += int(cpu)
            cycles += int(cost)
            actors.append([])
        else:
            e.require(actors and len(line) < 2048)
            row = json.loads(line)
            audit_row(row, len(actors[-1]), stride, len(actors)-1)
            actors[-1].append(row)
    e.require(len(actors) == stride and len(set(map(len, actors))) == 1)
    return list(zip(*actors)), [ticks, cycles]


def memory(samples, elapsed, seconds):
    if not samples:
        e.require(seconds == 2)
        return None, None
    peak = 0
    history = []
    last = -1
    for at, roles in samples:
        e.require(type(at) is int and last < at <= last+3000 and len(roles) == 2)
        last = at
        for work, high, current in roles:
            e.require(all(type(v) is int for v in (work, high, current)))
            e.require(0 < current <= high and 0 < work <= 512 << 20)
        peak = max(peak, h.MAPPING+sum(r[1] for r in roles))
        history.append(sum(r[2] for r in roles))
    e.require(peak <= 512 << 20 and elapsed*1000 <= last < (seconds+120)*1000)
    # Compare in-flight samples only. Final output formatting is in peak commit.
    if elapsed < 120:
        return peak, None
    first = max(value for (at, _), value in zip(samples, history) if at < 60000)
    final = max(value for (at, _), value in zip(samples, history)
                if (elapsed-60)*1000 <= at < elapsed*1000)
    return peak, final-first


def audit_timing(producers, reader):
    # All actors use the same monotonic epoch. A range counted as complete
    # by any latency cutoff must also have started by that cutoff. Its
    # reservation and read durations cannot exceed the total latency.
    e.require(reader[6] >= max(row[6] for row in producers) and
              reader[7] >= sum(row[7] for row in producers), "reader timing")
    for cutoff in range(1, 7):
        done = sum(reader[12][:cutoff])
        e.require(done <= sum(reader[13][:cutoff]) and
                  all(done <= sum(sum(row[field][:cutoff]) for row in producers)
                      for field in (12, 13)), "reader timing")


def failure_detail(windows, offers, matches, failure):
    """Preserve the two stages of each actor's latency at the first failed second."""
    if failure is None:
        return None

    def delays(rows):
        return [dict(over_1ms=sum(row[12][5:]), over_5ms=row[12][6],
                     secondary_over_50us=sum(row[13][2:]), refused=row[8], lost=row[14])
                for row in rows]

    i = failure-1
    return dict(window=windows[i], drain=len(windows)-failure,
                issue=delays(offers[i]), completion=delays(matches[i]))


def replay(record, *, diagnose=False):
    e.require(set(record) == {"seconds", "peak", "memory", "logs"})
    seconds = record["seconds"]
    e.require(type(seconds) is type(record["peak"]) is int)
    e.require(seconds in STAGES and 0 < record["peak"] <= 512)
    writer, reader = record["logs"]
    offers, cpu_w = parse(writer, 16, timed=seconds > 2)
    matches, cpu_r = parse(reader, 2, timed=seconds > 2)
    elapsed = len(offers)
    e.require(0 < elapsed == len(matches) <= seconds)
    peak, growth = memory(record["memory"], elapsed, seconds)
    if seconds > 2:
        e.require(cpu_w[0] > 0 and cpu_r[0] > 0 and min(cpu_w[1], cpu_r[1]) > 0)
    windows = []
    for w, (src, dst) in enumerate(zip(offers, matches)):
        def totals(group):
            return [sum(r[i] for r in group) for i in (3, 4, 5, 8, 14, 15)]
        # Actor parity determines the destination. A global total could hide
        # a missing acknowledgement on one lane and an extra one on another.
        for lane, actor in enumerate(dst):
            producers = src[lane::2]
            e.require(totals(producers) == totals([actor]), "unexplained work")
            audit_timing(producers, actor)
        count, pages, _, rejected, lost, _ = totals(src)
        late = sum(sum(r[12][5:]) for r in src)
        tail = max(r[6] for r in src+dst)-((w+1)*SECOND-50000)
        held = max(r[9] for r in src)
        e.require(held <= record["peak"])
        windows.append(dict(second=w+1, offered=pages, matched=pages-lost, refused=rejected,
                            late=late, pending=sum(r[7] for r in dst), peak=held, tail_ns=tail,
                            passed=not lost and held < 512 and late <= count//100 and tail <= 5000000))
    failure = next((r["second"] for r in windows if not r["passed"]), None)
    e.require(elapsed == seconds or failure, "incomplete run")
    e.require(failure is None or elapsed <= failure+1, "late stop")
    if diagnose:
        return failure_detail(windows, offers, matches, failure)
    return dict(seconds=seconds, elapsed=elapsed, windows=windows, peak=record["peak"],
                cpu=[cpu_w, cpu_r], commit_bound=peak, growth=growth, failure=failure,
                passed=elapsed == seconds and not failure and record["peak"] < 512 and
                (growth is None or growth <= 16 << 20))


def summary(result):
    """Reviewed numeric series only. Keep failed observations and separate drain."""
    failure = result["failure"]
    windows = result["windows"][:failure]

    def worst(group):
        return [max(row[k] for row in group) for k in ("late", "peak", "tail_ns", "pending")]

    total = sum(w["offered"] for w in windows)
    matched = sum(w["matched"] for w in windows)
    minutes = [worst(windows[i:i+60]) for i in range(0, len(windows), 60)]
    return dict(target=result["seconds"], passed=result["passed"], measured=len(windows),
                drain=result["elapsed"]-len(windows), offered=total, matched=matched,
                failure=failure, refused=sum(w["refused"] for w in windows),
                means=[round(sum(w[k] for w in windows)/len(windows), 4)
                       for k in ("late", "peak", "tail_ns", "pending")],
                worst=worst(windows), minutes=minutes, private_growth=result["growth"],
                commit_bound=result["commit_bound"], global_peak=result["peak"])


def study(path, seconds=None, *, diagnose=False):
    if seconds is not None:
        e.require(not path.exists())
        record = capture(seconds)
        with gzip.open(path, "xt", encoding="ascii") as out:
            out.write(e.encode(record))
    e.require(path.stat().st_size <= 256 << 20)
    with gzip.open(path, "rt", encoding="ascii") as stream:
        raw = stream.read((192 << 20)+1)
    e.require(len(raw) <= 192 << 20)
    return replay(json.loads(raw), diagnose=diagnose)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("journal", type=Path)
    cli.add_argument("--capture", type=int, choices=STAGES)
    view = cli.add_mutually_exclusive_group()
    view.add_argument("--summary", action="store_true")
    view.add_argument("--failure", action="store_true",
                      help="first failed second by actor, null if no window failed")
    args = cli.parse_args()
    if args.failure and args.capture is not None:
        cli.error("--failure requires an existing journal")
    result = study(args.journal, args.capture, diagnose=args.failure)
    print(e.encode(summary(result) if args.summary else result))
