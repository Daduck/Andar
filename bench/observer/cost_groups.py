"""Descriptive within-pair differences after validating a cost report. No qualification."""
import argparse
import json
from pathlib import Path


def counters(member, start, end):
    rows = member["groups"][start:end]
    workers = [w for row in rows for w in row["workers"]+row["births"]]
    return dict(us=sum(r["us"] for r in rows),
                backend_ns=sum(r["backend"]["cpu_ns"] for r in rows),
                workers_ns=sum(w["cpu_ns"] for w in workers),
                voluntary=sum(r["backend"]["voluntary"] for r in rows),
                births=sum(len(r["births"]) for r in rows))


def delta(pair, i):
    a, b = pair if i == 0 or i % 2 else reversed(pair)
    if a["mapped"] or b["mapped"] != (i > 0):
        raise ValueError("unexpected stock/A2 order")
    for member in pair:
        if len(member["groups"]) != 4 or counters(member, 0, 4)["us"] != member["us"]:
            raise ValueError("incomplete block")
    result = {}
    for key, start, end in (("early", 0, 1), ("late", 1, 4), ("all", 0, 4)):
        x, y = counters(a, start, end), counters(b, start, end)
        result[key] = {field: y[field]-x[field] for field in x}
        result[key]["cpu_ns"] = result[key]["backend_ns"]+result[key]["workers_ns"]
    return result


def describe(report):
    rows = []
    order = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    for cell, (method, width) in zip(report["cells"], order, strict=True):
        if (cell["method"], cell["width"]) != (method, width):
            raise ValueError("unexpected order")
        for profile in ("stream", "cold"):
            control, *changes = [delta(pair, i) for i, pair in
                                 zip(range(6), cell[profile]["pairs"], strict=True)]
            slower = [r for r in changes if r["all"]["us"] > 0]
            rows.append(dict(method=method, width=width, profile=profile,
                             control=control, changes=changes, slower=len(slower),
                             more_cpu=sum(r["all"]["cpu_ns"] > 0 for r in slower),
                             still_slower=sum(r["late"]["us"] > 0 for r in slower)))
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    args = cli.parse_args()
    print(json.dumps(describe(json.loads(args.report.read_bytes())), sort_keys=True))
