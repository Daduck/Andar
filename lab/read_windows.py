"""Explore early and later groups in a verified untimed read-call study."""
import argparse
import json
from pathlib import Path
from statistics import median

from . import evidence as e, read_calls


def describe(pairs):
    def changes(role):
        result = {}
        for field in ("calls", "voluntary", "cpu_ns", "returned", "kernel_ticks", "user_ticks"):
            values = []
            for low, high in pairs:
                a, b = [sum(m[r+"_"+field] for r in role) for m in (low, high)]
                if not a:
                    break  # Never discard a pair to get a nonzero denominator.
                values.append(100*(b-a)/a)
            result[field] = round(median(values), 2) if len(values) == len(pairs) else None
        return result

    def cpu(m):
        return m["backend_cpu_ns"]+m["worker_cpu_ns"]

    return dict(pairs=len(pairs), joint=sum(read_calls.compare(*p) for p in pairs),
                cpu_up=sum(cpu(b) > cpu(a) for a, b in pairs),
                births=sum(m["births"] for pair in pairs for m in pair),
                involuntary=[sum(m["backend_involuntary"]+m["worker_involuntary"] for m in side)
                             for side in zip(*pairs)],
                median_pct=changes(("backend", "worker")),
                backend_pct=changes(("backend",)), worker_pct=changes(("worker",)))


def windows(stock, reference):
    read_calls.qualify(reference)
    cells = stock["cells"]
    e.require(read_calls.summarize(cells, reference) == stock["summary"], "stock summary")
    result = {}
    for label, selection in (("1-8", slice(1)), ("9-32", slice(1, 4)), ("1-32", slice(4))):
        bins = {}
        for cell in cells:
            for profile in ("stream", "cold"):
                for pair in cell[profile]:
                    low, high = sorted(pair, key=lambda member: member["width"])
                    sides = []
                    for member in (low, high):
                        groups = member["groups"]
                        e.require([g["first"] for g in groups] == [1, 9, 17, 25], "scan windows")
                        sides.append(read_calls.totals(dict(groups=groups[selection])))
                    step = f'{low["width"]}-{high["width"]}'
                    for key in (profile+"-"+step, step, "unchanged" if high["width"] == 128 else "fewer"):
                        bins.setdefault(key, []).append(sides)
        result[label] = {key: describe(pairs) for key, pairs in bins.items()}
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stock", type=Path)
    cli.add_argument("widths", type=Path)
    args = cli.parse_args()
    print(e.encode(windows(json.loads(args.stock.read_bytes()), json.loads(args.widths.read_bytes()))))
