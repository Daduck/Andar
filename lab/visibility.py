"""Audit backend counters independently of EXPLAIN and page residence."""
import argparse
import hashlib
import json
from pathlib import Path

from . import evidence as e, frozen, isolated, pressure, slot


def documents(raw):
    text = raw.decode("ascii")
    decoder = json.JSONDecoder()
    while text.strip():
        text = text.lstrip()
        item, end = decoder.raw_decode(text)
        yield item
        text = text[end:]


def delta(left, right):
    e.require(len(left) == len(right) == 3 and
              all(type(a) is int and type(b) is int and 0 <= a <= b for a, b in zip(left, right)),
              "invalid counter interval")
    return [b-a for a, b in zip(left, right)]


def review(raw, method, prepared=False):
    stream = documents(raw)
    cells = []
    for width in (8, 128):
        for workload in ("point", "scan"):
            e.require(next(stream) == [method, f"{width}kB", "8192", "16", workload], "cell settings")
            if prepared:
                cached = next(stream)[0]["Plan"]
                e.require("Actual Rows" not in cached and cached["Node Type"] ==
                          ("Index Scan" if workload == "point" else "Aggregate"), "preparation executed")
            first, second, prior = next(stream), next(stream), next(stream)
            setup, idle = delta(first, second), delta(second, prior)
            observations = []
            for phase in ("cold", "warm", "repeat"):
                plan = next(stream)[0]["Plan"]
                node = plan if workload == "point" else plan["Plans"][0]
                e.require(node["Relation Name"] == "fixture" and
                          (node["Node Type"], node["Actual Rows"]) ==
                          (("Index Scan", 1) if workload == "point" else ("Seq Scan", 50000)), "plan")
                current = next(stream)
                reads, size, hits = delta(prior, current)
                blocks = plan["Shared Read Blocks"]
                if workload == "scan" and phase == "cold":
                    e.require(blocks > 0, "missing scan")
                expected = 3 if workload == "point" else 222
                matches = (not any(idle[:2]) and size == blocks*frozen.PAGE
                           and (not prepared or phase != "cold" or blocks == expected))
                observations.append(dict(phase=phase, operations=reads, bytes=size, hits=hits,
                                         plan_reads=blocks, plan_hits=plan["Shared Hit Blocks"],
                                         reconciled=matches))
                prior = current
            cells.append(dict(method=method, width=width, workload=workload,
                              setup=setup, idle=idle, passes=observations))
    e.require(list(stream) == [], "extra samples")
    return cells


def study(root, run=False, prepared=False):
    if run:
        isolated.prepare(root)
    results = []
    for method in frozen.METHODS:
        path = root/method
        if run:
            path.mkdir()
            script = (pressure.SQL/"visibility.sh").read_text(encoding="utf-8")
            isolated.execute(path, 512, 300, f"method={method}\nprepared={int(prepared)}\n"+script, b"")
        raw = (path/"output").read_bytes()
        e.require(len(raw) <= 4*1024**2, "evidence budget")
        digest = hashlib.sha256(raw).hexdigest()
        if run:
            pressure.save(path/"receipt.json", dict(sha256=digest))
        e.require(pressure.read(path/"receipt.json") == dict(sha256=digest), "changed receipt")
        results.extend(review(raw, method, prepared))
    return results


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--prepared", action="store_true")
    args = parser.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.run, args.prepared)))
