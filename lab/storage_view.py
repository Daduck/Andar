"""Recheck local journals and export only numerical observations and fixed labels."""
import argparse
from datetime import date
from pathlib import Path

from . import capture, evidence as e, exposure, frozen, io_study, observer, pressure, quiet, slot, visibility


def metrics(root, narrow=False):
    results = io_study.verify(root, narrow)
    out = []
    for r in results:
        for cell in r["cells"]:
            out.append(dict(cap=r["cap"], depth=cell["depth"], stride=cell["stride"], narrow=narrow,
                            verdict=cell["verdict"], process=cell["process"], guest=cell["guest"]))
    return results[0]["digest"], out


def diagnostic(row):
    cost = row["cost"]
    scan = row["scan"]
    return dict(method=row["method"], width=row["width"], operations=scan["operations"],
                workers=scan["workers"], vector=scan["vector"], pairs=row["pairs"],
                unresolved=row["unresolved"], replayed=row["replayed"], partial=row["short"],
                faults=len(row["faults"]), noise=cost["noise"], changes=cost["changes"],
                band=cost["band"], verdict=cost["verdict"],
                cache=[[entry["hits"] for entry in member] for member in row["reuse"]],
                reads=[pair[i%2][1] for i, pair in enumerate(cost["samples"]) if i])


def followup_view(journal, control, binary, day):
    e.require(date.fromisoformat(day).isoformat() == day, "review date")
    stock = quiet.study(Path(control), journal)["cells"]
    traces = capture.study(Path(binary), journal)
    rows = []
    for cell, trace in zip(stock, traces, strict=True):
        e.require((cell["method"], cell["width"]) == (trace["method"], trace["width"]),
                  "different study cells")
        rows.append(dict(method=cell["method"], width=cell["width"],
                         noise=[p["noise"] for p in cell["pairs"]],
                         matched=[p["matched"] for p in cell["pairs"]],
                         records=trace["records"], pairs=trace["pairs"],
                         faults=len(trace["faults"]), replayed=trace["replayed"]))
    return dict(day=day, cells=rows)


def exposure_view(prior, stock, check, day, *, guest=False, host_log=None):
    e.require(date.fromisoformat(day).isoformat() == day, "review date")
    e.require(host_log is None or guest, "guest activity requires a guest reference")
    if guest:
        from bench.observer import check_stock, check_widths
        from . import activity
        e.require(pressure.read(Path(stock)/"build.json") == pressure.read(Path(check)/"build.json"),
                  "different guest builds")
        stage = "million-stock"
        if host_log is not None:
            activity.confirm(Path(stock), Path(host_log))
            stage = "guarded-stock"
        controls = exposure.study(Path(stock), Path(prior), stage, widths_root=Path(check))
        checks = exposure.study(Path(check), Path(prior), "million")
        check_widths.check(Path(check), checks)
        check_stock.check(Path(stock), controls, checks)
    else:
        controls = exposure.study(Path(stock), Path(prior), "stock")
        checks = exposure.study(Path(check), Path(prior), "check")
    rows = []
    for cell, trace in zip(controls["cells"], checks["cells"], strict=True):
        row = dict(method=cell["method"], width=cell["width"], records=trace["records"],
                   pairs=trace["pairs"], faults=len(trace["faults"]), replayed=trace["replayed"])
        for key in exposure.PROFILES:
            pairs = cell[key]
            reads = [r for pair in pairs for m in pair["members"] for r in m["profile"]]
            observed = trace["buffers"]["16"] if guest else trace
            match = "same_scans" if guest else "matched"
            row[key] = dict(noise=[p["noise"] for p in pairs], matched=[p[match] for p in pairs],
                            low=min(reads), high=max(reads), observed=min(observed[key]["profile"]))
        rows.append(row)
    view = dict(day=day, cells=rows)
    if host_log is not None:
        logs = [c["activity"] for c in controls["cells"]]
        view["activity"] = dict(members=sum(c["members"] for c in logs),
                                samples=sum(c["samples"] for c in logs),
                                max_gap_ms=max(c["max_gap_ms"] for c in logs))
    return view


def export(io, width, pages, original, prepared, directory, journal=None, followup=None,
           sustained=None, guest=None, guarded=None):
    e.require(not followup or journal, "7b.1 requires the original journal")
    e.require(not sustained or followup, "7b.2 requires the binary reference")
    e.require(not guest or sustained, "guest control requires the earlier 7b.2 study")
    e.require(not guarded or guest, "include the unguarded guest control first")
    digest, baseline = metrics(io)
    other, follow = metrics(width, True)
    e.require(digest == other, "different fixtures")
    raw = frozen.study(pages)
    fields = ("heap", "index", "pages", "padding", "observations", "unique", "plans")
    forks = [dict(method=m, cache=frozen.cached(pages/m, row), **{k: row[k] for k in fields})
             for m, row in raw.items()]
    counters = [dict(prepared=flag, **row) for flag, source in ((False, original), (True, prepared))
                for row in visibility.study(source, prepared=flag)]
    extra = {}
    if journal:
        extra["observer"] = [diagnostic(r) for r in observer.study(journal, reuse=True)]
    if followup:
        extra["followup"] = followup_view(journal, *followup)
    if sustained:
        extra["exposure"] = exposure_view(followup[1], *sustained)
    if guest:
        extra["guest"] = exposure_view(followup[1], *guest, guest=True)
    if guarded:
        stock, million, transcript, day = guarded
        extra["guarded"] = exposure_view(followup[1], stock, million, day, guest=True,
                                         host_log=transcript)
    directory.mkdir(exist_ok=False, parents=True)
    for name, cells in (("5c", baseline+follow), ("7a", forks), ("7b", counters)):
        data = dict(version=1, cells=cells)
        if name == "7b":
            data.update(extra)
        pressure.save(directory/(name+".json"), data)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--journal", type=Path, help="optional range observer study")
    parser.add_argument("--followup", nargs=3, metavar=("STOCK", "BINARY", "REVIEW_DATE"),
                        help="7b.1 journals and their UTC review date")
    parser.add_argument("--sustained", nargs=3, metavar=("STOCK", "CHECK", "REVIEW_DATE"),
                        help="7b.2 journals and their UTC review date")
    parser.add_argument("--guest", nargs=3, metavar=("STOCK", "MILLION", "REVIEW_DATE"),
                        help="independent million-row guest journals and their UTC review date")
    parser.add_argument("--guarded", nargs=4, metavar=("STOCK", "MILLION", "HOST_LOG", "REVIEW_DATE"),
                        help="guarded control, matching width journal and separate host transcript")
    for key in ("io", "width", "pages", "original", "prepared", "directory"):
        parser.add_argument(key, type=Path)
    with slot.exclusive():
        export(**vars(parser.parse_args()))
