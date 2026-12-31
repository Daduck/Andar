"""Run a private PostgreSQL source-build observer against one frozen fixture per cell."""
import argparse
from pathlib import Path
import re
import tempfile
import tarfile

from . import activity, evidence as e, frozen, isolated, pressure, slot, observer_events as ev

HERE = e.ROOT/"bench/observer"
CELLS = [(method, width) for method in frozen.METHODS for width in (8, 128)]
HEAP_PAGES = {50_000: 222, 400_000: 1770, 1_000_000: 4425}
PRECHECK = {"group-stock": "group-check", "cpu-stock": "cpu-check", "split-stock": "split-check"}
READ_CHECKS = ("read-check", "serial-check", "wait-check", "demand-check")
LIMITS = ("limit-check", *READ_CHECKS)
STOCK = ("stock", "million-stock", "sequence", *PRECHECK.values(), *activity.GUARDED)


def launch(path, method, width, smoke, packet, *, stock_only=False, binary=False, exposure=None,
           nonce=None):
    prelude = ""
    limits = exposure in LIMITS
    e.require((limits or exposure in activity.GUARDED) == (nonce is not None), "activity channel")
    admission = None
    if exposure is not None:
        e.require(exposure in (*STOCK, "check", "widths", "million", "mapped", "read-widths", "serial-widths", *LIMITS) and
                  binary and smoke and stock_only == (limits or exposure in STOCK), "exposure stage")
        prelude = f"exposure={exposure}\n"+(HERE/"exposure.sh").read_text()+"\n"
        if limits or exposure in ("scheduler", *PRECHECK, *PRECHECK.values()):
            prelude += "cat >scheduler.sh <<'SAMPLE'\n"+(HERE/"scheduler.sh").read_text()+"\nSAMPLE\n"
        if nonce is not None:
            admission = list(activity.tickets(nonce, method, width, alternate=limits,
                                              reads=exposure in READ_CHECKS,
                                              intervention_run=exposure == "demand-check"))
            prelude += f"nonce={nonce}\npacket_size={len(packet)}\n"
    else:
        e.require(not binary or (smoke and not stock_only), "binary correctness only")
    run_cell(path, method, width, smoke, stock_only, binary, prelude, packet, admission)


def run_cell(path, method, width, smoke, stock_only, binary, prelude, packet, admission):
    path.mkdir()
    fixture = (pressure.SQL/"frozen.sh").read_text()
    program = ("cat >fixture.sh <<'FROZEN'\nset -euo pipefail\n"+fixture+"\nFROZEN\n"
               + f"export method={method}\nwidth={width}\nsmoke={int(smoke)}\nstock_only={int(stock_only)}\n"
               + f"binary={int(binary)}\n" + prelude + (HERE/"run.sh").read_text())
    isolated.execute(path, 512, 900, program, packet, admission=admission)
    pressure.save(path/"receipt.json", dict(sha256=frozen.sha((path/"output").read_bytes())))


def files(path):
    out = path/"output"
    e.require(out.stat().st_size <= 128*1024**2, "oversize journal")
    e.require(pressure.read(path/"receipt.json") == dict(sha256=frozen.sha(out.read_bytes())),
              "changed journal")
    items = {}
    with tarfile.open(out, "r:") as archive:
        for record in archive:
            e.require(record.isreg() and not record.sparse and record.name not in items, "bad record")
            items[record.name] = archive.extractfile(record).read()
    return items


def replay_cache(scratch, report, members):
    results = []
    e.require(len(members) == 5, "observed members")
    for pages in members:
        e.require(sorted(pages[:222]) == list(range(222)) and
                  all(0 <= p < 222 for p in pages), "heap warmup")
        (scratch/"observed.txt").write_text("".join(f"{i}\n" for i in pages))
        rows = frozen.cached(scratch, dict(report, observations=len(pages)))
        for row in rows:
            row["misses"] -= 222
            e.require(row["misses"] >= 0 and row["hits"]+row["misses"] == len(pages)-222,
                      "cache coverage")
        results.append(rows)
    return results


def evaluate(path, method, width, smoke=False, reuse=False, *, binary=False):
    data = files(path)
    if binary:
        e.require(smoke and not reuse, "binary correctness only")
        count = ev.decode_cell(data)
    with tempfile.TemporaryDirectory(dir=path) as temp:
        scratch = Path(temp)
        archive = scratch/"output"
        archive.write_bytes(data.pop("export.tar"))
        report, raw, _ = frozen.inspect(frozen.unpack(archive), method)
        mapping, catalog = {}, report["manifest"]
        for name, source in catalog["mapping"].items():
            _, db, rel = source.split("/")
            size = report["heap" if name == "fixture" else "index"]
            mapping[1663, int(db), int(rel), 0] = (catalog["offsets"][name+".bin"], size)
        heap = int(catalog["mapping"]["fixture"].split("/")[-1])
        e.require(report["heap"] == 222, "unexpected heap")
        result, indices, members = analyze(data, mapping, heap, method, width, smoke)
        if binary:
            e.require(count == 2*result["pairs"]+len(result["faults"]), "event loss")
            result["records"] = count
        (scratch/"pages.bin").write_bytes(raw)
        (scratch/"observed.txt").write_text("".join(f"{i}\n" for i in indices))
        report["observations"] = len(indices)
        frozen.oracle(scratch, report, "pack")
        frozen.oracle(scratch, report, "verify")
        frozen.challenge(scratch, report)
        if reuse:
            result["reuse"] = replay_cache(scratch, report, members)
        result.update(replayed=len(indices), unique=len(set(indices)), generation=report["generation"],
                      trace=e.digest(indices))
        return result


def analyze(data, mapping, heap, method, width, smoke, *, rows=50_000):
    large = rows != 50_000
    e.require(rows in HEAP_PAGES and (not large or smoke), "unknown fixture or candidate timing")
    pages = HEAP_PAGES[rows]
    expected_sum = 7*rows*(rows+1)//2
    e.require(data.pop("cell") == f"{method} {width} {int(smoke)}\n".encode(), "cell mismatch")
    builds = data.pop("builds").decode().splitlines()
    e.require(len(builds) == 2 and builds[0][:64] != builds[1][:64] and
              all(re.fullmatch(r"[a-f0-9]{64}  local/bin/"+name, line)
                  for name, line in zip(("postgres", "observed"), builds)), "build pair")
    result = dict(method=method, width=width, builds=builds)
    metapage = next(offset for key, (offset, _) in mapping.items() if key[2] != heap)
    indices, all_events, members = [], [], []

    def events(name):
        groups = ev.parse(data.pop(name+".events"), mapping, width//8)
        for group in groups.values():
            if name not in ("partial", "error", "cancel"):
                e.require(all(r.status == 1 and not flag for r, _, flag in group), "unexpected outcome")
            all_events.extend(group)
            indices.extend(ev.blocks(group, mapping))
        return groups

    e.require(not events("setup"), "stock emitted events")
    for work, expected, answer in (("point", 4 if large else 3, 294), ("scan", pages, expected_sum)):
        groups = events(work)
        e.require(list(groups) == ["prepare", "cold", "warm", "answer"], "coverage phases")
        e.require(ev.blocks(groups["prepare"], mapping) == [metapage], "planning metapage")
        plans, total = ev.explain(data.pop(work+".sql"), work, rows=rows)
        cold = groups["cold"]
        returned = ev.blocks(cold, mapping)
        e.require(total == answer and len(plans) == 2 and plans[0][:2] == (expected, 0)
                  and plans[1][:2] == (0, expected) and not groups["warm"] and not groups["answer"]
                  and len(returned) == len(set(returned)) == expected, "buffer coverage")
        e.require(all(r.kind == "A" for r, _, _ in cold), "wrong read path")
        if work == "scan":
            e.require(sorted(returned) == list(range(pages)), "missing heap block")
            if large and width > 8:
                e.require(any(r.length > 1 for r, _, _ in cold), "missing combined operation")
            else:
                e.require(len(cold) == (pages if width == 8 else 18), "combined operation coverage")
        else:
            e.require(0 in returned and sum(j >= pages for j in returned) == expected-1, "index path")
        workers = sum(other for _, other, _ in cold)
        if method == "sync":
            e.require(not workers, "unexpected worker")
        elif work == "scan":
            e.require(workers > 0, "missing worker")
        result[work] = dict(blocks=len(returned), operations=len(cold), workers=workers,
                            prepare=len(groups["prepare"]), hits=plans[1][1],
                            vector=sum(r.length > 1 for r, _, _ in cold))

    single = events("single")
    e.require(list(single) == ["prefetch", "read"], "synchronous steps")
    e.require(data.pop("single.sql").splitlines() == [b"16", b"16"], "synchronous answers")
    for group, kind in (("prefetch", "P"), ("read", "S")):
        rows = single[group]
        e.require(len(rows) == 16 and
                  [r.start for r, _, _ in rows if r.kind == kind and r.rel == heap and r.length == 1]
                  == list(range(16)), "synchronous coverage")
    result["faults"] = []
    for fault in (["partial"] if width > 8 else [])+["error", "cancel"]:
        phases = events(fault)
        e.require(list(phases) == ["inject"], "injection phase")
        failed = phases["inject"]
        answer = data.pop(fault+".sql").decode().strip()
        result["faults"].append(ev.check_fault(fault, failed, mapping, heap, answer,
                                               pages=pages, total=expected_sum))
        phases = events("recover-"+fault)
        e.require(list(phases) == ["recover"], "recovery phase")
        recovered = phases["recover"]
        e.require(data.pop("recover-"+fault+".sql").strip() == str(expected_sum).encode() and
                  sorted(i for i in ev.blocks(recovered, mapping) if i < pages) == list(range(pages)),
                  "failed recovery")
    if not smoke:
        samples = []
        for i in range(6):
            pair = []
            for side in range(2):
                name = f"time-{i}-{side}"
                plans, total = ev.explain(data.pop(name+".sql"), "scan")
                groups = events(name)
                e.require(list(groups) == ["prepare", *[f"pass{j}" for j in range(9)], "answer"],
                          "timed phases")
                e.require(total == 8750175000 and len(plans) == 9, "timed answers")
                observed = i != 0 and side == i % 2
                e.require(not groups["prepare"] and (observed or not any(groups.values())),
                          "unexpected preparation or stock events")
                member = []
                for j, (reads, hits, _) in enumerate(plans):
                    group = groups[f"pass{j}"]
                    pages = ev.blocks(group, mapping)
                    if observed and j == 0:
                        # The first EXECUTE also plans. Its metapage precedes the heap.
                        e.require(pages[:1] == [metapage] and reads == 222, "warmup metapage")
                        pages = pages[1:]
                    e.require(reads+hits == 222 and len(pages) == len(set(pages)) ==
                              (reads if observed else 0) and all(j < 222 for j in pages),
                              "unobserved timed blocks")
                    member.extend(pages)
                if observed:
                    members.append(member)
                elapsed = sum(p[2] for p in plans[1:])
                pair.append([elapsed, sum(p[0] for p in plans[1:]), sum(p[1] for p in plans[1:])])
            samples.append(pair)
        result["cost"] = ev.timing(samples)
    e.require(not data, "unclassified record")
    result.update(pairs=len(all_events), unresolved=0, prefetch=sum(r.kind == "P" for r, _, _ in all_events),
                  short=sum(r.status == 2 for r, _, _ in all_events),
                  errors=sum(r.status == 4 for r, _, _ in all_events))
    return result, indices, members


def study(root, archive=None, reuse=False):
    if archive:
        isolated.prepare(root)
        packet = archive.read_bytes()
        pressure.save(root/"payload.json", dict(sha256=frozen.sha(packet)))
    records = []
    for method, width in CELLS:
        path = root/f"{method}-{width}"
        if archive:
            launch(path, method, width, False, packet)
        records.append(evaluate(path, method, width, reuse=reuse))
    e.require(len({r["generation"] for r in records}) == 4 and
              len({tuple(r["builds"]) for r in records}) == 1, "series mismatch")
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--run", type=Path, help="reviewed stock and observer build tar")
    parser.add_argument("--reuse", action="store_true", help="check the post-study LRU histories")
    args = parser.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.run, args.reuse)))
