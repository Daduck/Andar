"""Export post-hoc eight-scan counters from an already verified wait intervention."""
import argparse
import csv
import json
from pathlib import Path
import sys

from lab import demand, evidence as e


def rows(report, check):
    e.require(report["summary"] == check["summary"] and check["scans"] == 1536
              and check["receipts"] == 144 and check["boundaries"] == 240, "recount")
    windows = report["summary"]["windows"]
    e.require(len(report["cells"]) == 4, "cell count")
    for i, cell in enumerate(report["cells"]):
        reverse = i % 2 == 1
        for profile in ("stream", "cold"):
            pairs = cell[profile][::-1] if reverse else cell[profile]
            for step, pair in zip(("normal", "24", "128"), pairs, strict=True):
                a, b = pair[::-1] if reverse else pair
                e.require(len(a["groups"]) == len(b["groups"]) == 4, "block count")
                for name, lo, hi in (("1-32", 0, 32), ("1-8", 0, 8), ("9-32", 8, 32)):
                    recorded = windows[name][profile+"-"+step][i]
                    e.require(recorded == dict(normal=demand.interval(a, lo, hi),
                                               other=demand.interval(b, lo, hi),
                                               reversed=reverse), "window mismatch")
                for j, (left, right) in enumerate(zip(a["groups"], b["groups"], strict=True)):
                    start = 8*j
                    x, y = [demand.interval(m, start, start+8) for m in (a, b)]
                    e.require(left["first"] == right["first"] == start+1 and x["cpu"] > 0, "group")
                    yield dict(cell=i+1, profile=profile, comparison=step, reverse=reverse,
                               first=start+1, last=start+8, cpu_a_ns=x["cpu"], cpu_b_ns=y["cpu"],
                               change_pct=round(100*(y["cpu"]-x["cpu"])/x["cpu"], 4),
                               involuntary_a=left["backend"]["involuntary"],
                               involuntary_b=right["backend"]["involuntary"],
                               voluntary_a=x["switches"], voluntary_b=y["switches"],
                               waits_a=x["waits"], waits_b=y["waits"],
                               reads_a=x["count"], reads_b=y["count"])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    cli.add_argument("check", type=Path)
    args = cli.parse_args()
    records = list(rows(json.loads(args.report.read_bytes()), json.loads(args.check.read_bytes())))
    e.require(len(records) == 96, "incomplete blocks")
    writer = csv.DictWriter(sys.stdout, fieldnames=list(records[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(records)
