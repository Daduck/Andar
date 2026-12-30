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


def exposure_view(prior, stock, check, day):
    e.require(date.fromisoformat(day).isoformat() == day, "review date")
    controls = exposure.study(Path(stock), Path(prior), "stock")
    checks = exposure.study(Path(check), Path(prior), "check")
    rows = []
    for cell, trace in zip(controls["cells"], checks["cells"], strict=True):
        row = dict(method=cell["method"], width=cell["width"], records=trace["records"],
                   pairs=trace["pairs"], faults=len(trace["faults"]), replayed=trace["replayed"])
        for key in exposure.PROFILES:
            pairs = cell[key]
            reads = [r for pair in pairs for m in pair["members"] for r in m["profile"]]
            row[key] = dict(noise=[p["noise"] for p in pairs], matched=[p["matched"] for p in pairs],
                            low=min(reads), high=max(reads), observed=min(trace[key]["profile"]))
        rows.append(row)
    return dict(day=day, cells=rows)


def export(io, width, pages, original, prepared, directory, journal=None, followup=None, sustained=None):
    e.require(not followup or journal, "7b.1 requires the original journal")
    e.require(not sustained or followup, "7b.2 requires the binary reference")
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
    for key in ("io", "width", "pages", "original", "prepared", "directory"):
        parser.add_argument(key, type=Path)
    with slot.exclusive():
        export(**vars(parser.parse_args()))
