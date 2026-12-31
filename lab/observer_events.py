"""Join storage requests to shared completions. Never infer pages from timing."""
from dataclasses import dataclass
from statistics import quantiles
import struct

from . import evidence as e, visibility

PAGE = 8192
RECORD = struct.Struct("<2scciiQiIIIiIIiiiI")


def decode(raw, counter):
    """Translate binary events in append order for the unchanged 7b parser."""
    e.require(len(counter) == 4, "missing event count")
    total = int.from_bytes(counter, "little")
    e.require(0 < total <= len(raw)//RECORD.size, "event count or truncation")
    seen = set()
    offset = 0
    lines = []
    while offset < len(raw):
        if raw.startswith(b"STEP ", offset):
            end = raw.find(b"\n", offset, offset+32)
            e.require(end > offset+5 and raw[offset+5:end].isalnum(), "step marker")
            lines.append(raw[offset:end+1])
            offset = end+1
            continue
        e.require(len(raw)-offset >= RECORD.size, "truncated event")
        tag, phase, kind, *fields, ticket = RECORD.unpack_from(raw, offset)
        e.require(tag == b"A1" and phase in (b"B", b"F", b"E")
                  and kind in (b"S", b"A", b"P"), "event format")
        e.require(1 <= ticket <= total and ticket not in seen, "event ticket")
        seen.add(ticket)
        numbers = " ".join(map(str, fields)).encode("ascii")
        lines.append(b"ANDAR "+phase+b" "+kind+b" "+numbers+b"\n")
        offset += RECORD.size
    e.require(len(seen) == total, "missing events")
    return b"".join(lines), total


def decode_mapped(raw, counter):
    """Read only quiescent A2 files. Reservations define order, publication proves completion."""
    total = int.from_bytes(counter, "little")
    e.require(len(counter) == 4 and 0 < total <= 1 << 19 and
              len(raw) == total*RECORD.size, "mapped count")
    result = bytearray()
    events = 0
    for i in range(total):
        pos = i*RECORD.size
        tag, phase, kind, *fields, ticket = RECORD.unpack_from(raw, pos)
        e.require(ticket == i+1, "unpublished or misplaced slot")
        if tag == b"M2":
            name = raw[pos+4:pos+60].rstrip(b"\0")
            e.require(phase == kind == b"\0" and 0 < len(name) <= 24 and name.isalnum(),
                      "mapped step")
            result.extend(b"STEP "+name+b"\n")
        else:
            e.require(tag == b"A2" and phase in (b"B", b"F", b"E")
                      and kind in (b"S", b"A", b"P"), "mapped format")
            result.extend(b"ANDAR "+phase+b" "+kind+b" "+" ".join(map(str, fields)).encode()+b"\n")
            events += 1
    e.require(events > 0, "empty mapped capture")
    return bytes(result), events


def decode_cell(files, *, mapped=False):
    decode_file = decode_mapped if mapped else decode
    total = 0
    for path in list(files):
        if path.endswith(".events") and path != "setup.events":
            counter = path.removesuffix(".events")+".count"
            e.require(counter in files, "missing counter")
            files[path], count = decode_file(files[path], files.pop(counter))
            total += count
    return total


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


def check_fault(name, events, mapping, heap, answer, *, pages=222, total=8750175000):
    faults = [(i, r) for i, (r, _, flag) in enumerate(events) if flag]
    e.require(len(faults) == 1, "fault coverage")
    i, fault = faults[0]
    e.require(fault.rel == heap and fault.fork == 0, "wrong fault target")
    e.require(all(flag or r.status == 1 for r, _, flag in events), "secondary failure")
    if name == "partial":
        tail = range(fault.start+fault.done, fault.start+fault.length)
        later = blocks(events[i+1:], mapping)
        e.require(fault.status == 2 and fault.done == 1 and all(later.count(j) == 1 for j in tail)
                  and answer == str(total), "unreconciled retry")
        e.require(sorted(j for j in blocks(events, mapping) if j < pages) == list(range(pages)),
                  "partial scan coverage")
    elif name == "error":
        e.require(fault.status == 4 and answer == "58030:", "I/O error")
    else:
        e.require(name == "cancel" and fault.status == 1 and answer == "57014:", "timeout")
    return dict(name=name, requested=fault.length, completed=fault.done,
                terminal=len(events), returned=sum(r.done for r, _, _ in events))


def explain(raw, work, *, rows=50000):
    docs = list(visibility.documents(raw))
    result = []
    for doc in docs[:-1]:
        plan = doc[0]["Plan"]
        if "Actual Rows" in plan:
            node = plan if work == "point" else plan["Plans"][0]
            e.require(node["Relation Name"] == "fixture" and
                      (node["Node Type"], node["Actual Rows"]) ==
                      (("Index Scan", 1) if work == "point" else ("Seq Scan", rows)), "plan")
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
