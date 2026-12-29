"""Join storage requests to shared completions. Never infer pages from timing."""
from dataclasses import dataclass
from statistics import quantiles

from . import evidence as e, visibility

PAGE = 8192


@dataclass(frozen=True)
class Event:
    kind: str
    owner: int
    slot: int
    generation: int
    pid: int
    spc: int
    db: int
    rel: int
    fork: int
    start: int
    length: int
    status: int
    done: int
    raw: int

    def key(self):
        return self.kind, self.owner, self.slot, self.generation

    def target(self):
        return self.spc, self.db, self.rel, self.fork, self.start, self.length


def parse(raw, relations, limit):
    """IDs are local to a single server restart and its fixed export."""
    groups, pending, injected, seen = {}, {}, set(), set()
    group = None
    for line in raw.decode("ascii").splitlines():
        fields = line.split()
        e.require(fields, "empty record")
        if fields[0] == "STEP":
            e.require(len(fields) == 2 and fields[1] not in groups and not pending, "step boundary")
            group = fields[1]
            groups[group] = []
            continue
        e.require(group and len(fields) == 16 and fields[0] == "ANDAR", "event shape")
        r = Event(fields[2], *map(int, fields[3:]))
        stage, key = fields[1], r.key()
        e.require(r.kind in ("A", "S", "P") and r.pid > 0 and r.owner >= 0 and r.generation >= 0
                  and (r.slot >= 0 if r.kind == "A" else r.slot == -1 and r.owner == r.pid),
                  "request identity")
        target = (r.spc, r.db, r.rel, r.fork)
        e.require(target in relations and 0 <= r.start < r.start+r.length <= relations[target][1],
                  "outside generation")
        e.require(r.kind == "P" or r.length <= limit, "combine limit")
        if stage == "B":
            e.require(key not in seen and (r.status, r.done, r.raw) == (0, 0, 0), "duplicate request")
            pending[key] = r
            seen.add(key)
            continue
        e.require(key in pending and pending[key].target() == r.target(), "unmatched event")
        if stage == "F":
            e.require(key not in injected and r.kind == "A" and
                      (r.status, r.done, r.raw) == (0, 0, 0), "fault marker")
            injected.add(key)
            continue
        e.require(stage == "E", "phase")
        if r.kind == "P":
            e.require(r.done == r.raw == 0 and r.status == 1, "advice outcome")
        elif r.status == 1:
            e.require(r.done == r.length and r.raw == r.done*PAGE, "short success")
        elif r.status == 2:
            e.require(0 < r.done < r.length and r.raw == r.done*PAGE, "partial completion")
        else:
            e.require(r.status == 4 and r.done == 0 and r.raw < 0, "unknown outcome")
        groups[group].append((r, pending.pop(key).pid != r.pid, key in injected))
    e.require(not pending, "missing outcome")
    return groups


def blocks(events, mapping):
    return [mapping[r.target()[:4]][0]+r.start+i for r, _, _ in events for i in range(r.done)]


def check_fault(name, events, mapping, heap, answer):
    faults = [(i, r) for i, (r, _, flag) in enumerate(events) if flag]
    e.require(len(faults) == 1, "fault coverage")
    i, fault = faults[0]
    e.require(fault.rel == heap and fault.fork == 0, "wrong fault target")
    e.require(all(flag or r.status == 1 for r, _, flag in events), "secondary failure")
    if name == "partial":
        tail = range(fault.start+fault.done, fault.start+fault.length)
        later = blocks(events[i+1:], mapping)
        e.require(fault.status == 2 and fault.done == 1 and all(later.count(j) == 1 for j in tail)
                  and answer == "8750175000", "unreconciled retry")
        e.require(sorted(j for j in blocks(events, mapping) if j < 222) == list(range(222)),
                  "partial scan coverage")
    elif name == "error":
        e.require(fault.status == 4 and answer == "58030:", "I/O error")
    else:
        e.require(name == "cancel" and fault.status == 1 and answer == "57014:", "timeout")
    return dict(name=name, requested=fault.length, completed=fault.done,
                terminal=len(events), returned=sum(r.done for r, _, _ in events))


def explain(raw, work):
    docs = list(visibility.documents(raw))
    result = []
    for doc in docs[:-1]:
        plan = doc[0]["Plan"]
        if "Actual Rows" in plan:
            node = plan if work == "point" else plan["Plans"][0]
            e.require(node["Relation Name"] == "fixture" and
                      (node["Node Type"], node["Actual Rows"]) ==
                      (("Index Scan", 1) if work == "point" else ("Seq Scan", 50000)), "plan")
            result.append((plan["Shared Read Blocks"], plan["Shared Hit Blocks"],
                           round(doc[0]["Execution Time"]*1000)))
    return result, docs[-1]


def timing(samples):
    e.require(len(samples) == 6 and all(len(pair) == 2 and all(row[0] > 0 for row in pair)
                                      for pair in samples), "pair count or duration")
    base = samples[0][0][0]
    e.require(base > 0, "zero reference")
    noise = abs(100*(base-samples[0][1][0])/base)
    work = all(l[1:] == r[1:] for l, r in samples)
    changes = []
    for i, pair in enumerate(samples[1:], 1):
        stock, probe = pair[1-i%2][0], pair[i%2][0]
        e.require(min(stock, probe) > 0, "empty work")
        changes.append(100*(stock-probe)/stock)
    band = quantiles(changes, n=4, method="inclusive")
    verdict = ("inconclusive" if not work or noise > 5 else
               "diagnostic only" if band[1] < -5 or band[0] < -10 else "within budget")
    return dict(noise=noise, matched=work, changes=changes, band=band, samples=samples, verdict=verdict)
