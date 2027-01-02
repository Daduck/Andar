"""Private finite reader handoff diagnostics. Time and journal budgets are per job."""
import argparse
import gzip
import json
import os
from pathlib import Path

from . import evidence as e, handoff as h

COUNT = 2048
POLICIES = ("fixed", "earliest", "local", "rotate")
VARIANTS = (*POLICIES, "legacy", "precheck", "blocked", "backlog")
MS = 10**6


def width(i, seed):
    block, group = divmod(i//16, 16)
    factor = 5 if seed >= 1301 else 3
    return 1+(5*i + ((group ^ (group >> 1))+factor*block+seed)*(2*seed+1)+seed)%16


def capture(case):
    _, d, lanes, gap, seed, policy, writers, readers, delay, light = case
    config = f"{VARIANTS.index(policy)}-{writers}-{readers}-{delay}"
    source = ("help", d, lanes, gap, seed, "steady", "light" if light else "pace")
    with h.session(source, 60) as s:
        for role in h.ROLES:
            s.start(role, "pace", sample=os.name=="nt", fixture=config)
        memory = []
        if os.name == "nt":
            for role in h.ROLES:
                s.marker(role, "sample")
                memory.append(h.memory(s.children[role]))
            for child in s.children.values():
                child.stdin.write(b"\n")
                child.stdin.flush()
        for child in s.children.values():
            e.require(child.wait(s.left()) == 0)
        text = s.control("seal")
        s.control("seal", code=76)
        for role in h.ROLES:
            log = s.log(role).read_text(encoding="ascii")
            text += log.removesuffix("sample\n")
        return [s.epoch, memory, text]


def quantiles(series):
    a = sorted(series)
    return [a[(len(a)*p+999)//1000-1] for p in (500,950,990,999)] if a else []


def burst_counts(offers, acks, resume, until):
    """Count page events in a half-open interval, including pending work."""
    issued = published = released = refused = 0
    for i, (sent,n,state,_,issue) in offers.items():
        if resume <= issue < until:
            issued += n
        if resume <= sent < until:
            if state == 1:
                published += n
            else:
                refused += n
        if state == 1 and resume <= acks[i][1] < until:
            released += n
    return issued, published, released, refused


def replay(case, record, *, details=False):
    _, d, lanes, gap, seed, policy, writers, readers, delay, light = case
    epoch, memory, text = record
    e.require(type(epoch) is int and 0 < epoch <= 2**63 and len(text) < 2 << 20)
    lines = iter(text.splitlines())

    def read(label):
        parts = next(lines, "").split()
        e.require(parts and parts[0] == label, "record order")
        return list(map(int, parts[1:]))

    peak, meta, slots = read("pool")
    e.require(0 < peak <= 512 and (meta, slots) == (5120,524288))
    e.require(len(memory) in (0,2))
    bound = h.MAPPING
    for working, high, current in memory:
        e.require(0 < current <= high and 0 < working <= 256 << 20)
        bound += high
    e.require(bound <= 512 << 20)
    cpu = [0,0]
    cycles = [0,0]

    def counters(side, ticks, cost):
        e.require((ticks >= 0 and cost > 0) if memory else ticks == cost == -1)
        if memory:
            cpu[side] += ticks
            cycles[side] += cost

    ns = gap*1000
    cut = COUNT//2*ns
    resume = cut+delay*MS
    offers = {}
    lag, reserves, checks, release, queue, scheduled = [], [], [], [], [], []
    probes = lost = refused = 0
    refusals = []
    end = 0
    binding = [epoch,d,lanes,gap,seed,int(light),VARIANTS.index(policy),writers,readers,delay]
    e.require(read("writer") == binding,"writer config")
    for actor in range(d):
        who, finish, ticks, cost = read("producer")
        e.require(who == actor and 0 < finish < 60000*MS)
        counters(0,ticks,cost)
        end = max(end,finish)
        prior = 0
        for seq in range(actor, COUNT, d):
            i, due, n, issue, held, sent, ok, busy, seen, failed, skipped = read("offer")
            e.require((i,due,n) == (seq,seq*ns,width(seq,seed)), "schedule")
            e.require(max(prior,due) <= issue <= sent <= finish)
            if seq == COUNT//2+actor and actor < writers:
                e.require(issue >= resume, "early producer")
            e.require(held == 0 if light else issue <= held <= sent)
            e.require(0 <= busy <= peak and ok in (0,1) and min(failed,skipped) >= 0)
            e.require(skipped == 0 or policy == "precheck")
            taken = seen-failed-skipped
            e.require(n <= seen <= 512 and 0 <= taken <= min(n,busy))
            e.require(taken == n if ok else seen == 512 and taken < n, "reservation")
            offers[i] = (sent,n,1 if ok else 2,busy,issue)
            prior = sent
            lag.append(issue-due)
            if not light:
                reserves.append(held-issue)
            probes += seen
            if not ok:
                lost += n
                refused += 1
                refusals.append(issue)
    acks = {}
    by_reader = []
    parks = []
    races = scans = helped = 0
    e.require(read("reader") == binding,"reader config")
    for actor in range(lanes):
        who, gen, ticks, cost, visits, misses, begin, stop = read("actor")
        e.require((who,gen) == (actor,epoch), "reader incarnation")
        counters(1,ticks,cost)
        e.require(visits >= 0 and misses >= 0 and (not light or visits == 0))
        e.require(cut <= begin <= stop < 60000*MS and stop >= resume
                  if actor < readers else begin == stop == 0, "park")
        races += misses
        scans += visits
        parks.append((begin,stop))
        by_reader.append(0)
        prior = 0
        # The exact per-actor count delimits empty and busy readers alike.
        count, = read("count")
        e.require(0 <= count <= COUNT)
        for _ in range(count):
            i, state, n, got, checked, done = read("ack")
            e.require(i in offers and i not in acks, "duplicate or unknown")
            sent, size, expected, busy, issue = offers[i]
            e.require((state,n) == (expected,size) and max(sent,prior) <= got <= done < 60000*MS)
            e.require(done <= begin or got >= stop, "parked owner")
            e.require(checked == 0 if light else got <= checked <= done)
            e.require(policy not in ("fixed","legacy") or i%lanes == actor, "wrong reader")
            acks[i] = (got, done, actor)
            prior = done
            end = max(end,done)
            if state == 1:
                by_reader[-1] += n
                helped += n * (i%lanes != actor)
                scheduled.append(done-i*ns)
                queue.append(got-sent)
                if not light:
                    checks.append(checked-got)
                    release.append(done-checked)
    e.require(next(lines,None) is None and len(acks) == COUNT, "incomplete ledger")
    stride = max(d,lanes)
    for i in range(stride,COUNT):
        e.require(acks[i-stride][1] <= acks[i][0], "stream order")
    e.require(sum(by_reader)+lost == 17408 and scheduled, "page conservation")
    # Keep a time neighborhood of the first pressure crossing and refusal.
    def context(at):
        if at is None:
            return []
        rows = sorted((issue,i,sent,got,done,n,busy,state,actor)
                      for i,(sent,n,state,busy,issue) in offers.items()
                      for got,done,actor in [acks[i]])
        pos = next(k for k,r in enumerate(rows) if r[0] >= at)
        return rows[max(0,pos-8):pos+9]

    pressure = min((issue for _,_,_,busy,issue in offers.values() if busy >= 384),default=None)
    tail = end-(COUNT-1)*ns
    recovered = max((done for i,(_,done,_) in acks.items() if i*ns < resume),default=resume)
    result = dict(case=case,peak=peak,lost=lost,refused=refused,probes=probes,scans=scans,races=races,
                helped=helped,pages=by_reader,pauses=parks,lag=quantiles(lag),tail=tail,
                reserve=quantiles(reserves),verify=quantiles(checks),release=quantiles(release),
                queue=quantiles(queue),scheduled=quantiles(scheduled),cpu=cpu if memory else None,
                cycles=cycles if memory else None,bound=bound if memory else None,
                recovery=max(0,recovered-resume),pages_s=round(sum(by_reader)*1e9/end,3),
                pressure=context(pressure),first=context(min(refusals,default=None)),
                passed=not lost and peak < 512 and quantiles(lag)[2]<=MS and tail<=5*MS)
    if details:
        result["comparison_ns"] = sum(checks) if checks else None
        result["release_ns"] = sum(release) if release else None
        result["timeline"] = [burst_counts(offers,acks,resume,resume+us*1000)
                              for us in range(100,501,100)] if writers==d and delay else []
    return result


def screen():
    for policy in (*POLICIES, "fixed", "fixed"):
        yield ("warm" if policy != "fixed" else "control",16,2,50,1201,policy,0,0,0,False)
    for name,w,r in (("normal",0,0),("one",1,0),("all",16,0),("reader",0,1)):
        for seed in range(1201,1206):
            for policy in POLICIES if seed%2 else reversed(POLICIES):
                yield (name,16,2,50,seed,policy,w,r,8 if w+r else 0,False)
            if name == "normal":
                yield ("reduced",16,2,50,seed,"fixed",0,0,0,True)


def confirmation():
    for name,w,r in (("normal",0,0),("one",1,0),("reader",0,1),("all",16,0)):
        for policy in ("legacy","rotate"):
            yield ("warm-"+name,16,2,50,1201,policy,w,r,8 if w+r else 0,False)
        for seed in (1201,*range(1301,1306)):
            for repeat in range(5):
                pair = ("legacy","legacy" if seed==1201 else "rotate")
                if (seed+repeat)%2 == 0:
                    pair = pair[::-1]
                for policy in pair:
                    yield (name,16,2,50,seed,policy,w,r,8 if w+r else 0,False)


def contention():
    variants = ("legacy","rotate","backlog")
    for policy in (*variants,"legacy","legacy"):
        yield ("prepare",16,2,50,1201,policy,0,0,0,False)
    for name,w,r in (("normal",0,0),("one",1,0),("all",16,0),("reader",0,1)):
        for seed in range(1201,1206):
            for policy in variants if seed%2 else reversed(variants):
                yield (name,16,2,50,seed,policy,w,r,8 if w+r else 0,False)


def diagnostics():
    variants = ("legacy","fixed","rotate","precheck","blocked")
    for policy in (*variants,"legacy","legacy"):
        yield ("prepare",16,2,50,1201,policy,0,0,0,False)
    for name,writers in (("normal",0),("all",16)):
        for seed in range(1201,1206):
            for policy in variants if seed%2 else reversed(variants):
                yield (name,16,2,50,seed,policy,writers,0,8 if writers else 0,False)
    for d in (1,4,16):
        for lanes in (1,2,4):
            for gap in (200,50,10,2):
                for policy in ("fixed","rotate"):
                    yield ("scale",d,lanes,gap,1201,policy,0,0,0,False)
    for w,r in ((1,0),(4,0),(16,0),(0,1),(0,2),(4,1),(16,2)):
        for delay in (1,2,4,8):
            for policy in ("fixed","rotate"):
                yield ("stall",16,2,50,1201,policy,w,r,delay,False)


def study(path, cases, record=False, *, details=False):
    rows = []
    epochs = set()
    with gzip.open(path, "xt" if record else "rt", encoding="ascii") as journal:
        for case in cases:
            if record:
                raw = capture(case)
                journal.write(e.encode([case,raw])+"\n")
                journal.flush()
                e.require(path.stat().st_size < 256 << 20)
            else:
                identity, raw = json.loads(journal.readline(2 << 20))
                e.require(tuple(identity)==case, "case")
            e.require(raw[0] not in epochs, "repeated generation")
            epochs.add(raw[0])
            rows.append(replay(case,raw,details=details))
        if not record:
            e.require(not journal.read(1))
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("journal", type=Path)
    cli.add_argument("--capture", action="store_true")
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--diagnostics",dest="series",action="store_const",const=diagnostics)
    mode.add_argument("--contention",dest="series",action="store_const",const=contention)
    mode.add_argument("--confirm",dest="series",action="store_const",const=confirmation)
    cli.set_defaults(series=screen)
    args = cli.parse_args()
    print(e.encode(study(args.journal,args.series(),args.capture)))
