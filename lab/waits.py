"""Stock PostgreSQL read-stream counters. A wait decision need not sleep."""
import argparse
import json
from pathlib import Path

from . import evidence as e, read_calls


def sample(node, pages):
    count, waits = node.get("I/O Count"), node.get("I/O Waits")
    peak, capacity = node.get("Max Prefetch Distance"), node.get("Prefetch Capacity")
    size, distance = node.get("Average I/O Size"), node.get("Average Prefetch Distance")
    active = node.get("Average I/Os In Progress")
    e.require(all(type(n) is int for n in (count, waits, peak, capacity)) and
              0 <= waits <= count <= pages and count > 0 and 0 <= peak <= capacity,
              "read-stream counts")
    e.require(all(type(v) in (float, int) for v in (size, distance, active)) and
              active == 1 and 0 <= distance <= peak and abs(size-pages/count) <= 0.000500001,
              "read-stream averages")
    return dict(count=count, waits=waits, distance=round(distance*1000), peak=peak, capacity=capacity)


def interval(member, start, end):
    rows = member["io"][start:end]
    groups = member["groups"][start//8:end//8]
    counts = read_calls.totals(dict(groups=groups))
    return dict(count=sum(r["count"] for r in rows), waits=sum(r["waits"] for r in rows),
                distance=sum(r["distance"] for r in rows), scans=len(rows),
                switches=counts["backend_voluntary"], births=counts["births"],
                cpu=counts["backend_cpu_ns"]+counts["worker_cpu_ns"])


def match(a, b):
    e.require(a["count"] == b["count"] > 0 and a["scans"] == b["scans"] > 0
              and a["cpu"] > 0, "unequal wait comparison")
    return (5*(b["waits"]-a["waits"]) >= 2*a["count"] and
            a["distance"]-b["distance"] >= 1000*a["scans"] and
            b["switches"] > a["switches"] and 20*b["cpu"] >= 21*a["cpu"])


def study(stock, reference):
    read_calls.qualify(reference)
    cells = stock["cells"]
    e.require(read_calls.summarize(cells, reference) == stock["summary"], "stock summary")
    result = {}
    for start, end in ((0, 32), (0, 8), (8, 32)):
        bins = {}
        for cell in cells:
            for profile in ("stream", "cold"):
                for pair in cell[profile]:
                    low, high = sorted(pair, key=lambda m: m["width"])
                    for m in pair:
                        e.require(len(m["io"]) == 32 and
                                  [g["first"] for g in m["groups"]] == [1, 9, 17, 25], "wait coverage")
                    a, b = interval(low, start, end), interval(high, start, end)
                    key = f'{profile}-{low["width"]}-{high["width"]}'
                    row = dict(first=pair[0]["width"], low=a, high=b)
                    if high["width"] == 128:
                        row["match"] = match(a, b)
                    bins.setdefault(key, []).append(row)
        result[f"{start+1}-{end}"] = bins
    counts = {p: sum(row["match"] for row in result["1-32"][p+"-24-128"])
              for p in ("stream", "cold")}
    return dict(windows=result, matches=counts, supported=min(counts.values()) >= 3)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("stock", type=Path)
    cli.add_argument("reference", type=Path)
    args = cli.parse_args()
    print(e.encode(study(json.loads(args.stock.read_bytes()), json.loads(args.reference.read_bytes()))))
