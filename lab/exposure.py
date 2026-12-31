"""7b.2 stock controls, untimed binary checks and request-width measurements."""
import argparse
from pathlib import Path
import re
import tempfile
import uuid

from . import activity, capture, evidence as e, frozen, isolated, observer, observer_events as ev
from . import cpu_modes, pressure, quiet, scan_groups, scheduler, slot, visibility, waits, wait_trace

PROFILES = ("stream", "cold")
BUFFERS = (2, 4, 8, 16)
SWEEPS = {"mapped": (16,), "widths": BUFFERS, "million": (16,), "read-widths": (16,), "serial-widths": (16,)}
READ_CELLS = [("worker", size) for size in (8, 16, 24, 128)]
STAGES = (*observer.STOCK, "check", *SWEEPS)
ROWS = 400000


def plans(raw, timed, rows=ROWS, *, io=None, diagnostic=None):
    e.require(rows in (ROWS, 1_000_000), "unknown fixture")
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
        if io is not None:
            sample = waits.sample(node, reads)
            if diagnostic:
                mode, width = diagnostic
                sample.update(wait_trace.trace(node, mode, sample["count"], reads, width))
            io.append(sample)
        result.append((reads, hits, us))
    return result


def widths(groups, profile, width):
    e.require(width in (8, 16, 24, 128) and len(profile) == 32, "width matrix")
    histograms = []
    missed = []
    for i, reads in enumerate(profile, 1):
        counts = [0]*(width//8)
        for r, _, _ in groups[f"pass{i}"]:
            e.require(1 <= r.done <= len(counts), "invalid completion width")
            counts[r.done-1] += 1
        e.require(sum(n*c for n, c in enumerate(counts, 1)) == reads, "width accounting")
        if width > 8 and (not reads or 2*counts[0] > reads):
            missed.append(i)
        histograms.append(counts)
    return dict(histograms=histograms, width_failures=missed)


def member(data, label, method, width, mapping, indices, observed, *, buffers=None, rows=ROWS,
           stage=None, diagnose_ties=False, mode=None):
    mb = buffers if buffers is not None else (16 if rows == 1_000_000 else 2)
    e.require(buffers is None or (observed and buffers in BUFFERS), "untimed width probe only")
    concurrency = 1 if stage in ("serial-check", "serial-widths", "wait-check", "demand-check") else 16
    config = f"190000|{mb}MB|{concurrency}|off|0|{method}|{width}kB\n"
    e.require(data.pop(label+".settings") == config.encode(), "settings")
    limits = stage in observer.LIMITS
    timed = stage == "mapped-cost" or (not limits and not observed and stage not in observer.PRECHECK.values())
    io = [] if stage in ("wait-check", "demand-check") else None
    scans = plans(data.pop(label+".sql"), timed, rows, io=io, diagnostic=(mode, width) if mode else None)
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
    if io is not None:
        row["io"] = io[1:]
        if mode:
            row["mode"] = mode
    if timed:
        row["us"] = sum(s[2] for s in scans[1:])
    if limits or stage == "mapped-cost" or stage in observer.PRECHECK or stage in observer.PRECHECK.values():
        shots = [data.pop(f"{label}.at{n}") for n in scan_groups.EDGES]
        split = stage in ("split-check", "split-stock", "mapped-cost")
        if split:
            shots = [scan_groups.verify_masks(shot, "split") for shot in shots]
        modes = split or limits or stage in ("cpu-check", "cpu-stock")
        row["groups"] = scan_groups.series(shots, method, [s[2] for s in scans[1:]], modes=modes,
                                           diagnose_ties=diagnose_ties, fenced=limits or split,
                                           reads=split or stage in observer.READ_CHECKS)
        if modes:
            row["cpu"] = cpu_modes.totals(row["groups"])
    if buffers is not None or (stage == "mapped-cost" and observed):
        row.update(widths(groups, profile, width))
        row["exposure_failures"] = [i for i, n in enumerate(profile, 1) if n < floor]
    return row


def sequence(data, method, width, profile):
    settings = f"190000|16MB|16|off|0|{method}|{width}kB"
    markers = "".join(f"STEP pass{i}\n" for i in range(33))+"STEP answer\n"
    identities, blocks = [], []
    for name in ("first", "retained", "restart"):
        label = f"{profile}-{name}"
        config, pid, started = data.pop(label+".settings").decode("ascii").strip().rsplit("|", 2)
        e.require(config == settings and pid.isdecimal() and int(pid) > 0 and
                  re.fullmatch(r"[0-9]+\.[0-9]{6}", started), "sequence settings")
        identities.append((pid, started))
        if name != "retained":
            expected = markers*(2 if name == "first" else 1)
            e.require(data.pop(label+".events") == expected.encode(), "sequence steps")
        scans = plans(data.pop(label+".sql"), False, 1_000_000)
        blocks.append([reads for reads, _, _ in scans[1:]])
    e.require(identities[0] == identities[1] and identities[2][1] != identities[0][1],
              "backend or restart")
    first, retained, restart = blocks
    floor = 4425 if profile == "cold" else 3319
    return dict(first=first, retained=retained, restart=restart,
                exposed=all(min(b) >= floor for b in blocks), restarted=restart == first,
                differences=[i for i, (a, b) in enumerate(zip(first, retained), 1) if a != b])


def cell(path, method, width, builds, stage, nonce=None, *, diagnose_growth=False,
         diagnose_ties=False):
    data = observer.files(path)
    limits = stage in observer.LIMITS
    rows = 1_000_000 if stage in (*observer.LIMITS, "read-widths", "serial-widths", "million", "mapped",
                                  "million-stock", "sequence", *observer.PRECHECK.values(), *activity.GUARDED) else ROWS
    observed = not limits and stage not in observer.STOCK
    e.require(data.pop("stage") == (stage+"\n").encode() and
              data["builds"].decode().splitlines() == builds, "stage or build")
    count = ev.decode_cell(data, mapped=stage == "mapped") if observed else 0
    if stage == "mapped":
        e.require(len(builds) == 3 and builds[2].endswith("  local/bin/mark"), "mapped marker")
        data["builds"] = b"".join(data["builds"].splitlines(keepends=True)[:2])
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        archive = scratch/"output"
        archive.write_bytes(data.pop("export.tar"))
        report, raw, _ = frozen.inspect(frozen.unpack(archive), method, rows=rows)
        e.require(report["heap"] == observer.HEAP_PAGES[rows], "heap size")
        result = dict(method=method, width=width, generation=report["generation"])
        if limits or stage in activity.GUARDED:
            result["activity"] = activity.audit(data.pop("activity"), nonce, method, width,
                                                alternate=limits, reads=stage in observer.READ_CHECKS,
                                                intervention_run=stage == "demand-check")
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
            label = f"{profile}-{i}-{side}"
            size, mode = width, None
            if stage == "demand-check":
                size, mode = activity.intervention(width, i, side)
            elif limits:
                size = activity.limit_width(width, i, side, reads=stage in observer.READ_CHECKS)
            row = member(data, label, method, size, mapping, indices,
                         observed, buffers=buffers, rows=rows, stage=stage, diagnose_ties=diagnose_ties, mode=mode)
            if limits:
                row["width"] = size
            if stage == "scheduler":
                row["scheduler"] = scheduler.interval(data.pop(label+".before"),
                                                       data.pop(label+".after"), method,
                                                       diagnose_growth=diagnose_growth)
                e.require(row["scheduler"]["elapsed_cs"]*10000+10000 >= row["us"],
                          "short scheduler interval")
            return row

        if limits:
            for profile in PROFILES:
                result[profile] = [[read(profile, i, side) for side in range(2)] for i in range(3)]
        elif stage in observer.PRECHECK.values():
            result.update({p: read(p, 0, 0) for p in PROFILES})
        elif stage == "sequence":
            for profile in PROFILES:
                result[profile] = sequence(data, method, width, profile)
        elif stage in SWEEPS:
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


def eligible(cells, sizes=BUFFERS, *, matrix=observer.CELLS):
    e.require([(c["method"], c["width"]) for c in cells] == matrix, "incomplete matrix")

    def passes(mb):
        rows = (c["buffers"][str(mb)][p] for c in cells for p in PROFILES)
        return all(row["exposed"] and not row["width_failures"] for row in rows)

    return [mb for mb in sizes if passes(mb)]


def stock_result(cells, reference=None):
    pairs = []
    for i, cell_data in enumerate(cells):
        for profile in PROFILES:
            group = cell_data[profile]
            e.require(len(group) == 3, "missing stock pair")
            if reference is not None:
                target = reference["cells"][i]
                e.require(all(cell_data[k] == target[k] for k in ("method", "width")), "reference order")
                scans = target["buffers"]["16"][profile]["profile"]
                for pair in group:
                    pair["same_scans"] = all(m["profile"] == scans for m in pair["members"])
            pairs.extend(group)
    e.require(len(pairs) == 24, "incomplete stock matrix")
    result = dict(cells=cells, stable=all(p["stable"] for p in pairs),
                  exposed=all(m["exposed"] for p in pairs for m in p["members"]))
    if reference is not None:
        result["same_scans"] = all(p["same_scans"] for p in pairs)
        result["passed"] = result["stable"] and result["exposed"] and result["same_scans"]
    return result


def group_check(root, reference, build, candidate, stage):
    e.require(pressure.read(root/"build.json") == build and pressure.read(root/"request.json") ==
              dict(stage=stage, width_report=e.digest(reference), build=build,
                   candidate=candidate), "group check identity")
    cells = [cell(root/f"{m}-{w}", m, w, candidate["builds"], stage)
             for m, w in observer.CELLS]
    return qualify_groups(cells, reference)


def qualify_groups(cells, reference):
    e.require(len(cells) == 4 and len({c["generation"] for c in cells}) == 4, "group matrix")
    for c, ref in zip(cells, reference["cells"], strict=True):
        e.require((c["method"], c["width"]) == (ref["method"], ref["width"]), "group order")
        for p in PROFILES:
            e.require(c[p]["exposed"] and c[p]["profile"] == ref["buffers"]["16"][p]["profile"],
                      "untimed read profile")
    return dict(cells=cells, same_scans=True)


def study(root, prior, stage, archive=None, *, widths_root=None, groups_root=None,
          diagnose_growth=False, diagnose_ties=False):
    e.require(stage in STAGES, "unknown stage")
    matrix = READ_CELLS if stage in ("read-widths", "serial-widths") else observer.CELLS
    e.require(not diagnose_growth or (stage == "scheduler" and archive is None),
              "offline scheduler diagnosis only")
    e.require(not diagnose_ties or (stage == "cpu-stock" and archive is None),
              "offline CPU diagnosis only")
    guarded = stage in activity.GUARDED
    e.require((stage in observer.PRECHECK) == (groups_root is not None), "group check required")
    e.require((stage in ("million-stock", *observer.PRECHECK.values(), *activity.GUARDED)) == (widths_root is not None),
              "million-row timing requires its width journal")
    reference = None
    identity = dict(stage=stage)
    if widths_root is not None:
        # Re-evaluate the untimed journal before creating any stock containers.
        reference = study(widths_root, prior, "million")
        e.require(reference["eligible_mib"] == [16], "width or exposure gate failed")
        identity["width_report"] = e.digest(reference)
    if guarded:
        identity["nonce"] = uuid.uuid4().hex if archive else pressure.read(root/"request.json")["nonce"]
    ref = pressure.read(prior/"request.json")
    candidate = ref["candidate"]
    if stage == "mapped":
        candidate = (capture.inspect_packet(archive.read_bytes(), ref["candidate"], mapped=True)
                     if archive else pressure.read(root/"request.json")["candidate"])
        e.require(candidate["builds"][0] == ref["candidate"]["builds"][0] and
                  candidate["builds"][1] != ref["candidate"]["builds"][1], "mapped identity")
    e.require(ref["build"] == pressure.read(prior/"build.json") and
              ref["build"]["image"] == pressure.IMAGE, "reference")
    if groups_root is not None:
        check = group_check(groups_root, reference, pressure.read(widths_root/"build.json"),
                            candidate, observer.PRECHECK[stage])
        identity["group_report"] = e.digest(check)
    if archive:
        packet = archive.read_bytes()
        e.require(capture.inspect_packet(packet, ref["original"], mapped=stage == "mapped") == candidate, "changed packet")
        build = isolated.prepare(root)
        if guarded or stage in observer.PRECHECK.values():
            e.require(build == pressure.read(widths_root/"build.json"), "different width environment")
        pressure.save(root/"request.json", dict(identity, candidate=candidate, build=build))
        for method, width in matrix:
            observer.launch(root/f"{method}-{width}", method, width, True, packet,
                            binary=True, stock_only=stage in observer.STOCK, exposure=stage,
                            nonce=identity.get("nonce"))
    build = pressure.read(root/"build.json")
    e.require(build["image"] == pressure.IMAGE and pressure.read(root/"request.json") ==
              dict(identity, candidate=candidate, build=build), "identity")
    if guarded or stage in observer.PRECHECK.values():
        e.require(build == pressure.read(widths_root/"build.json"), "different width environment")
    cells = [cell(root/f"{m}-{w}", m, w, candidate["builds"], stage, identity.get("nonce"),
                  diagnose_growth=diagnose_growth, diagnose_ties=diagnose_ties)
             for m, w in matrix]
    e.require(len({c["generation"] for c in cells}) == 4, "repeated generation")
    if stage in SWEEPS:
        return dict(cells=cells, eligible_mib=eligible(cells, SWEEPS[stage], matrix=matrix))
    if stage in observer.PRECHECK.values():
        return qualify_groups(cells, reference)
    if stage == "sequence":
        rows = [c[p] for c in cells for p in PROFILES]
        return dict(cells=cells, exposed=all(r["exposed"] for r in rows),
                    restarted=all(r["restarted"] for r in rows),
                    retained=all(not r["differences"] for r in rows))
    if stage in observer.STOCK:
        report = stock_result(cells, reference)
        if stage in observer.PRECHECK:
            report["groups"] = scan_groups.summary(cells)
        if stage in ("cpu-stock", "split-stock"):
            report["cpu"] = cpu_modes.summary(cells)
            if diagnose_ties:
                ties = sum(w["start_cs"] is None for c in cells for p in PROFILES for pair in c[p]
                           for m in pair["members"] for g in m["groups"] for w in g["births"])
                e.require(ties, "no ambiguous worker birth")
                report.update(passed=False, rejected="ambiguous worker birth", boundary_ties=ties)
        if stage == "scheduler":
            report["diagnostic"] = scheduler.summarize(cells)
            if diagnose_growth:
                e.require(report["diagnostic"].get("incomplete_workers"), "no worker growth")
                report.update(passed=False, rejected="worker growth")
        return report
    groups = [c[p] for c in cells for p in PROFILES]
    return dict(cells=cells, exposed=all(m["exposed"] for m in groups))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stage", choices=STAGES)
    cli.add_argument("root", type=Path)
    cli.add_argument("prior", type=Path, help="reviewed 7b.1 binary journal")
    cli.add_argument("--run", type=Path, help="reviewed 7b.1 binary archive")
    cli.add_argument("--width-journal", type=Path, help="required for million-row timing and replay")
    cli.add_argument("--group-journal", type=Path, help="matching untimed group or CPU journal")
    cli.add_argument("--host-log", type=Path, help="required for offline guarded replay")
    cli.add_argument("--diagnose-growth", action="store_true",
                     help="offline only, retain a rejected scheduler run with extra workers")
    cli.add_argument("--diagnose-ties", action="store_true",
                     help="offline only, retain a rejected CPU run with tied worker start ticks")
    args = cli.parse_args()
    if (args.stage in activity.GUARDED and not args.run) != bool(args.host_log):
        cli.error("--host-log is required only for guarded replay")
    with slot.exclusive():
        report = study(args.root, args.prior, args.stage, args.run, widths_root=args.width_journal,
                       groups_root=args.group_journal, diagnose_growth=args.diagnose_growth,
                       diagnose_ties=args.diagnose_ties)
        if args.host_log:
            activity.confirm(args.root, args.host_log)
        if args.stage in activity.GUARDED and args.run:
            pressure.save(args.root/"pending.json", report)
        else:
            print(e.encode(report))
