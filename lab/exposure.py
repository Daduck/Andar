"""7b.2 stock controls, untimed binary checks and request-width measurements."""
import argparse
from pathlib import Path
import tempfile

from . import capture, evidence as e, frozen, isolated, observer, observer_events as ev
from . import pressure, quiet, slot, visibility

PROFILES = ("stream", "cold")
BUFFERS = (2, 4, 8, 16)
SWEEPS = {"widths": BUFFERS, "million": (16,)}
ROWS = 400000
PAGES = observer.HEAP_PAGES[ROWS]
ANSWER = 560001400000


def plans(raw, timed, rows=ROWS):
    e.require(rows in (ROWS, 1_000_000) and (rows == ROWS or not timed), "untimed fixture")
    pages = observer.HEAP_PAGES[rows]
    docs = list(visibility.documents(raw))
    e.require(len(docs) == 35 and docs[-1] == 7*rows*(rows+1)//2 and
              "Actual Rows" not in docs[0][0]["Plan"], "scan count or answer")
    result = []
    for doc in docs[1:-1]:
        plan = doc[0]["Plan"]
        node, = plan["Plans"]
        e.require((plan["Node Type"], plan["Actual Rows"], node["Node Type"],
                   node["Relation Name"], node["Actual Rows"], node["Actual Loops"]) ==
                  ("Aggregate", 1, "Seq Scan", "fixture", rows, 1), "changed plan")
        reads, hits = plan["Shared Read Blocks"], plan["Shared Hit Blocks"]
        e.require(type(reads) is type(hits) is int and min(reads, hits) >= 0 and
                  reads+hits == pages, "scan accounting")
        e.require(("Execution Time" in doc[0]) == timed, "unexpected timing mode")
        us = round(doc[0]["Execution Time"]*1000) if timed else None
        e.require(not timed or us > 0, "nonpositive time")
        result.append((reads, hits, us))
    return result


def widths(groups, profile, width):
    e.require(width in (8, 128) and len(profile) == 32, "width matrix")
    histograms = []
    missed = []
    for i, reads in enumerate(profile, 1):
        counts = [0]*(width//8)
        for r, _, _ in groups[f"pass{i}"]:
            e.require(1 <= r.done <= len(counts), "invalid completion width")
            counts[r.done-1] += 1
        e.require(sum(n*c for n, c in enumerate(counts, 1)) == reads, "width accounting")
        if width == 128 and (not reads or 2*counts[0] > reads):
            missed.append(i)
        histograms.append(counts)
    return dict(histograms=histograms, width_failures=missed)


def member(data, label, method, width, mapping, indices, observed, *, buffers=None, rows=ROWS):
    mb = 2 if buffers is None else buffers
    e.require(buffers is None or (observed and buffers in BUFFERS), "untimed width probe only")
    config = f"190000|{mb}MB|16|off|0|{method}|{width}kB\n"
    e.require(data.pop(label+".settings") == config.encode(), "settings")
    scans = plans(data.pop(label+".sql"), not observed, rows)
    pages = observer.HEAP_PAGES[rows]
    groups = ev.parse(data.pop(label+".events"), mapping, width//8)
    e.require(list(groups) == ["prepare", *[f"pass{i}" for i in range(33)], "answer"], "steps")
    e.require(observed or not any(groups.values()), "stock events")
    for step, group in groups.items():
        e.require(all(r.kind == "A" and r.status == 1 and not fault
                      for r, _, fault in group), "unexpected outcome")
        blocks = ev.blocks(group, mapping)
        indices.extend(blocks)
        if step == "prepare":
            e.require(blocks == ([max(offset for offset, _ in mapping.values())] if observed else []),
                      "planning metapage")
            continue
        e.require(len(blocks) == len(set(blocks)) and all(i < pages for i in blocks),
                  "duplicate or non-heap completion")
        if observed:
            if step == "answer":
                e.require(len(blocks) >= max(0, pages-mb*128), "missing final scan")
            else:
                e.require(len(blocks) == scans[int(step[4:])][0], "coverage")
    profile = [s[0] for s in scans[1:]]
    floor = pages if label.startswith("cold-") else (3*pages+3)//4
    row = dict(profile=profile, reads=sum(profile), hits=pages*32-sum(profile),
               exposed=min(profile) >= floor, operations=sum(map(len, groups.values())))
    if not observed:
        row["us"] = sum(s[2] for s in scans[1:])
    if buffers is not None:
        row.update(widths(groups, profile, width))
        row["exposure_failures"] = [i for i, n in enumerate(profile, 1) if n < floor]
    return row


def cell(path, method, width, builds, stage):
    data = observer.files(path)
    rows = 1_000_000 if stage == "million" else ROWS
    observed = stage != "stock"
    e.require(data.pop("stage") == (stage+"\n").encode() and
              data["builds"].decode().splitlines() == builds, "stage or build")
    count = ev.decode_cell(data) if observed else 0
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        archive = scratch/"output"
        archive.write_bytes(data.pop("export.tar"))
        report, raw, _ = frozen.inspect(frozen.unpack(archive), method, rows=rows)
        e.require(report["heap"] == observer.HEAP_PAGES[rows], "heap size")
        result = dict(method=method, width=width, generation=report["generation"])
        mapping, catalog = {}, report["manifest"]
        for name, source in catalog["mapping"].items():
            _, db, rel = source.split("/")
            size = report["heap" if name == "fixture" else "index"]
            mapping[1663, int(db), int(rel), 0] = (catalog["offsets"][name+".bin"], size)
        heap = int(catalog["mapping"]["fixture"].split("/")[-1])
        indices = []
        if observed:
            # Keep each server restart's event stream in its original append order.
            controls = {k: data.pop(k) for k in list(data) if not k.startswith(("stream-", "cold-"))}
            checks, indices, _ = observer.analyze(controls, mapping, heap, method, width, True, rows=rows)
            result.update(faults=checks["faults"], scan=checks["scan"], pairs=checks["pairs"])
        else:
            e.require(data.pop("cell") == f"{method} {width} 1\n".encode() and
                      not data.pop("setup.events"), "stock cell")
            data.pop("builds")

        def read(profile, i, side, buffers=None):
            return member(data, f"{profile}-{i}-{side}", method, width, mapping, indices,
                          observed, buffers=buffers, rows=rows)

        if stage in SWEEPS:
            result["buffers"] = {}
            for mb in SWEEPS[stage]:
                profiles = {p: read(p, mb, 0, buffers=mb) for p in PROFILES}
                result["buffers"][str(mb)] = profiles
                result["pairs"] += sum(row["operations"] for row in profiles.values())
        else:
            for profile in PROFILES:
                if observed:
                    result[profile] = read(profile, 0, 0)
                    result["pairs"] += result[profile]["operations"]
                    continue
                result[profile] = [quiet.comparison(read(profile, i, 0), read(profile, i, 1))
                                   for i in range(3)]
        e.require(not data, "unclassified record")
        if observed:
            e.require(count == 2*result["pairs"]+len(result["faults"]), "event loss")
            (scratch/"pages.bin").write_bytes(raw)
            (scratch/"observed.txt").write_text("".join(f"{i}\n" for i in indices))
            report["observations"] = len(indices)
            frozen.oracle(scratch, report, "pack")
            frozen.oracle(scratch, report, "verify")
            frozen.challenge(scratch, report)
            result.update(records=count, replayed=len(indices), trace=e.digest(indices))
    return result


def eligible(cells, sizes=BUFFERS):
    e.require([(c["method"], c["width"]) for c in cells] == observer.CELLS, "incomplete matrix")

    def passes(mb):
        rows = (c["buffers"][str(mb)][p] for c in cells for p in PROFILES)
        return all(row["exposed"] and not row["width_failures"] for row in rows)

    return [mb for mb in sizes if passes(mb)]


def study(root, prior, stage, archive=None):
    e.require(stage in ("stock", "check", *SWEEPS), "unknown stage")
    ref = pressure.read(prior/"request.json")
    candidate = ref["candidate"]
    e.require(ref["build"] == pressure.read(prior/"build.json") and
              ref["build"]["image"] == pressure.IMAGE, "reference")
    if archive:
        packet = archive.read_bytes()
        e.require(capture.inspect_packet(packet, ref["original"]) == candidate, "changed packet")
        build = isolated.prepare(root)
        pressure.save(root/"request.json", dict(stage=stage, candidate=candidate, build=build))
        for method, width in observer.CELLS:
            observer.launch(root/f"{method}-{width}", method, width, True, packet,
                            binary=True, stock_only=stage == "stock", exposure=stage)
    build = pressure.read(root/"build.json")
    e.require(build["image"] == pressure.IMAGE and pressure.read(root/"request.json") ==
              dict(stage=stage, candidate=candidate, build=build), "identity")
    cells = [cell(root/f"{m}-{w}", m, w, candidate["builds"], stage) for m, w in observer.CELLS]
    e.require(len({c["generation"] for c in cells}) == 4, "repeated generation")
    if stage in SWEEPS:
        return dict(cells=cells, eligible_mib=eligible(cells, SWEEPS[stage]))
    groups = [c[p] for c in cells for p in PROFILES]
    if stage == "stock":
        pairs = [pair for group in groups for pair in group]
        return dict(cells=cells, stable=all(p["stable"] for p in pairs),
                    exposed=all(m["exposed"] for p in pairs for m in p["members"]))
    return dict(cells=cells, exposed=all(m["exposed"] for m in groups))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("stock", "check", *SWEEPS))
    cli.add_argument("root", type=Path)
    cli.add_argument("prior", type=Path, help="reviewed 7b.1 binary journal")
    cli.add_argument("--run", type=Path, help="reviewed 7b.1 binary archive")
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.prior, args.stage, args.run)))
