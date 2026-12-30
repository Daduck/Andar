"""7b.2 stock controls or untimed binary checks on a larger synthetic heap."""
import argparse
from pathlib import Path
import tempfile

from . import capture, evidence as e, frozen, isolated, observer, observer_events as ev
from . import pressure, quiet, slot, visibility

PROFILES = ("stream", "cold")
PAGES = 1770
ROWS = 400000
ANSWER = 560001400000


def plans(raw, timed):
    docs = list(visibility.documents(raw))
    e.require(len(docs) == 35 and docs[-1] == ANSWER and
              "Actual Rows" not in docs[0][0]["Plan"], "scan count or answer")
    result = []
    for doc in docs[1:-1]:
        plan = doc[0]["Plan"]
        node, = plan["Plans"]
        e.require((plan["Node Type"], plan["Actual Rows"], node["Node Type"],
                   node["Relation Name"], node["Actual Rows"], node["Actual Loops"]) ==
                  ("Aggregate", 1, "Seq Scan", "fixture", ROWS, 1), "changed plan")
        reads, hits = plan["Shared Read Blocks"], plan["Shared Hit Blocks"]
        e.require(type(reads) is type(hits) is int and min(reads, hits) >= 0 and
                  reads+hits == PAGES, "scan accounting")
        e.require(("Execution Time" in doc[0]) == timed, "unexpected timing mode")
        us = round(doc[0]["Execution Time"]*1000) if timed else None
        e.require(not timed or us > 0, "nonpositive time")
        result.append((reads, hits, us))
    return result


def member(data, label, method, width, mapping, indices, observed):
    config = f"190000|2MB|16|off|0|{method}|{width}kB\n"
    e.require(data.pop(label+".settings") == config.encode(), "settings")
    scans = plans(data.pop(label+".sql"), not observed)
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
        e.require(len(blocks) == len(set(blocks)) and all(i < PAGES for i in blocks),
                  "duplicate or non-heap completion")
        if observed:
            if step == "answer":
                e.require(len(blocks) >= PAGES-256, "missing final scan")
            else:
                e.require(len(blocks) == scans[int(step[4:])][0], "coverage")
    profile = [s[0] for s in scans[1:]]
    floor = PAGES if label.startswith("cold-") else (3*PAGES+3)//4
    row = dict(profile=profile, reads=sum(profile), hits=PAGES*32-sum(profile),
               exposed=min(profile) >= floor, operations=sum(map(len, groups.values())))
    if not observed:
        row["us"] = sum(s[2] for s in scans[1:])
    return row


def cell(path, method, width, builds, stage):
    data = observer.files(path)
    observed = stage == "check"
    e.require(data.pop("stage") == (stage+"\n").encode() and
              data["builds"].decode().splitlines() == builds, "stage or build")
    count = ev.decode_cell(data) if observed else 0
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        archive = scratch/"output"
        archive.write_bytes(data.pop("export.tar"))
        report, raw, _ = frozen.inspect(frozen.unpack(archive), method, rows=ROWS)
        e.require(report["heap"] == PAGES, "heap size")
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
            checks, indices, _ = observer.analyze(controls, mapping, heap, method, width, True, large=True)
            result.update(faults=checks["faults"], scan=checks["scan"], pairs=checks["pairs"])
        else:
            e.require(data.pop("cell") == f"{method} {width} 1\n".encode() and
                      not data.pop("setup.events"), "stock cell")
            data.pop("builds")
        for profile in PROFILES:
            def read(i, side):
                return member(data, f"{profile}-{i}-{side}", method, width, mapping, indices, observed)
            if observed:
                result[profile] = read(0, 0)
                result["pairs"] += result[profile]["operations"]
            else:
                result[profile] = [quiet.comparison(read(i, 0), read(i, 1)) for i in range(3)]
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


def study(root, prior, stage, archive=None):
    e.require(stage in ("stock", "check"), "unknown stage")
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
    groups = [c[p] for c in cells for p in PROFILES]
    if stage == "stock":
        pairs = [pair for group in groups for pair in group]
        return dict(cells=cells, stable=all(p["stable"] for p in pairs),
                    exposed=all(m["exposed"] for p in pairs for m in p["members"]))
    return dict(cells=cells, exposed=all(m["exposed"] for m in groups))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=("stock", "check"))
    cli.add_argument("root", type=Path)
    cli.add_argument("prior", type=Path, help="reviewed 7b.1 binary journal")
    cli.add_argument("--run", type=Path, help="reviewed 7b.1 binary archive")
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.prior, args.stage, args.run)))
