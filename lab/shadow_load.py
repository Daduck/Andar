"""Bounded Windows capture and portable replay of the offline page queue."""
import argparse
import gzip
import json
import os
from pathlib import Path
import subprocess as sp
import tempfile
import time

from . import evidence as e, runner

TOTAL = 4096
REFERENCE = (32, "fixed")
CHOICE = (512, "exact")


def schedule():
    for depth in (1, 4, 16):
        for config in (REFERENCE, CHOICE):
            yield "warm", depth, *config, 700, "normal"
        for _ in range(2):
            yield "aa", depth, *REFERENCE, 700, "normal"
        for seed in range(701, 706):
            for config in ((REFERENCE, CHOICE) if seed % 2 else (CHOICE, REFERENCE)):
                yield "pair", depth, *config, seed, "normal"
        for mode in ("light", "slow", "stalled"):
            yield "control", depth, *CHOICE, 701, mode
        yield "sensitivity", depth, 2048, "exact", 701, "normal"


def percentiles(ns):
    ordered = sorted(ns)
    return [ordered[(len(ns)*p+99)//100-1] for p in (50, 95, 99)] if ns else []


def replay(case, text, rss):
    kind, depth, pages, policy, seed, mode = case
    e.require(pages*8192 <= rss <= 256 << 20 and len(text) < 2 << 20, "process budget")
    lines = iter(text.splitlines())

    def read(label):
        tag, *parts = next(lines).split()
        e.require(tag == label and all(x.isascii() and x.isdecimal() for x in parts), "record")
        return list(map(int, parts))

    peak, meta, descriptors = read("pool")
    e.require(0 < peak <= pages and 0 < meta <= pages*128 and
              0 < descriptors <= pages*512, "metadata budget")
    accepted, refused, stops = {}, [], []
    service = [0]*depth
    matches_by_width = [0]*16
    last_seq = [-1]*depth
    last_send = [0]*depth
    offered = [0]*depth
    busy = producer = writer_cycles = 0
    for i in range(depth):
        owner, stop, cpu, cycles = read("producer")
        e.require(owner == i and 0 < stop < 60*10**9 and cycles > 0, "producer")
        stops.append(stop)
        producer += cpu
        writer_cycles += cycles
        for seq in range(TOTAL//depth):
            who, order, width, ok, used = read("offer")
            e.require((who, order) == (i, seq) and width == 1+(seq*5+i*3+seed)%16
                      and ok in (0, 1) and 0 <= used <= peak, "offer")
            busy += used
            offered[i] += width
            if ok:
                e.require(used >= (16 if policy == "fixed" else width), "unreserved")
                accepted[i, seq] = width
            else:
                refused.append(width)
    stop = max(stops)
    end = stop
    delivered = before_stop = matched = consumer = reader_cycles = 0
    queue, latency, transit = [], [], []
    consumers = min(depth, 2)
    for i in range(consumers):
        who, cpu, cycles = read("consumer")
        e.require(who == i and cycles > 0, "consumer")
        consumer += cpu
        reader_cycles += cycles
        last = 0
        # The channel assignment fixes the exact number of expected completions.
        count = sum(owner % consumers == i for owner, _ in accepted)
        for _ in range(count):
            owner, seq, start, sent, got, done = read("match")
            e.require((owner, seq) in accepted and owner % consumers == i
                      and last <= done < 60*10**9, "missing or duplicate match")
            e.require(seq > last_seq[owner] and start >= last_send[owner], "producer order")
            last_seq[owner], last_send[owner] = seq, sent
            width = accepted.pop((owner, seq))
            matches_by_width[width-1] += 1
            if mode != "light":
                e.require(0 <= start <= sent <= got <= done and sent <= stops[owner]
                          and last <= got, "delivery order")
                queue.append(got-sent)
                latency.append(done-start)
                transit.extend(((sent, 1), (got, -1)))
            else:
                e.require(start == sent == got == 0)
            last = done
            end = max(end, done)
            matched += width
            service[owner] += width
            if done <= stop:
                before_stop += width
                delivered += 1
    e.require(not accepted and next(lines, None) is None and sum(offered) == matched+sum(refused)
              and matched > 0, "unreconciled")
    # Each producer cycles through every width once per 16 offers.
    e.require(all(n <= TOTAL//16 for n in matches_by_width)
              and sum(w*n for w, n in enumerate(matches_by_width, 1)) == matched, "widths")
    e.require(mode != "stalled" or (before_stop == 0 and refused), "stall")
    # At equal clock ticks treat arrivals first, an upper bound on handoff depth.
    pending = high = 0
    for _, delta in sorted(transit, key=lambda x: (x[0], -x[1])):
        pending += delta
        high = max(high, pending)
    e.require(pending == 0)
    return dict(case=case, rss=rss, pool_metadata=meta, descriptors=descriptors,
                matches_by_width=matches_by_width,
                offered=offered, service=service, refused=len(refused), lost=sum(refused),
                matched=matched, before_stop=before_stop, pending_at_stop=TOTAL-len(refused)-delivered,
                producer_ns=stop, drain_ns=end-stop, live_pages_s=round(before_stop*1e9/stop, 3),
                pages_s=round(matched*1e9/end, 3), latency_ns=percentiles(latency),
                queue_ns=percentiles(queue), queue_high=high if transit else None,
                queue_mean=round(sum(queue)/end, 4) if queue else None,
                peak_pages=peak, mean_pages=busy/TOTAL, cpu_100ns=[producer, consumer],
                cycles=[writer_cycles, reader_cycles])


def capture(case, command="load"):
    exe = e.ROOT/"target/release/examples/page_queue.exe"
    cmd = [exe, command, *map(str, case[1:])]
    with tempfile.TemporaryDirectory() as root, (Path(root)/"out").open("xb") as sink, \
            (Path(root)/"out").open("rb", buffering=0) as output:
        start = time.monotonic()
        with sp.Popen(cmd, stdin=sp.PIPE, stdout=sink,
                      env=dict(os.environ, ANDAR_SAMPLE_RSS="1")) as child:
            try:
                # Take a high-water sample after the last row, before process exit.
                while child.poll() is None:
                    if time.monotonic()-start >= 60:
                        raise TimeoutError(case)
                    size = os.fstat(output.fileno()).st_size
                    e.require(size < 2 << 20)
                    if size >= 7:
                        output.seek(-7, 2)
                        if output.read() == b"sample\n":
                            break
                    time.sleep(.005)
                e.require(child.poll() is None, "early child exit")
                rss = runner.peak_bytes(child)
                child.communicate(input=b"\n", timeout=5)
                e.require(child.returncode == 0 and time.monotonic()-start < 60)
            finally:
                if child.poll() is None:
                    child.kill()
                    child.wait()
        output.seek(0)
        return output.read().decode("ascii").removesuffix("sample\n"), rss


def study(path, record):
    if record:
        e.require(os.name == "nt", "Windows capture only")
    rows = []
    with gzip.open(path, "xt" if record else "rt", encoding="ascii") as journal:
        for case in schedule():
            if record:
                text, rss = capture(case)
                journal.write(e.encode([case, text, rss])+"\n")
                journal.flush()
            else:
                identity, text, rss = json.loads(journal.readline(3 << 20))
                e.require(list(case) == identity)
            rows.append(replay(case, text, rss))
        if not record:
            e.require(not journal.read(1))
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("journal", type=Path)
    cli.add_argument("--capture", action="store_true")
    args = cli.parse_args()
    print(e.encode(study(args.journal, args.capture)))
