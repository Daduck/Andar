"""Summarize a checked 7c report. Keep full relay lifetimes separate from SQL clocks."""
import argparse
import json
from pathlib import Path
from statistics import median


def summarize(rows):
    if len(rows) != 5 or any(row["live_scans"] != 32 for row in rows):
        raise ValueError("incomplete relay series")
    result = {key: sum(r[key] for r in rows) for key in
              ("records", "bytes_each_way", "batches", "live_scans", "copy_ns", "echo_ns", "pending")}
    result.update({key: max(r[key] for r in rows) for key in
                   ("peak", "longest_echo_ns", "max_residence_ns")})
    result.update({key: median(r[key] for r in rows) for key in ("relay_ns", "peer_us")})
    return result


def describe(report):
    result = []
    order = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    for cell, (method, width) in zip(report["cells"], order, strict=True):
        if (cell["method"], cell["width"]) != (method, width):
            raise ValueError("unexpected order")
        for profile in ("stream", "cold"):
            records = []
            for i, pair in enumerate(cell[profile]["pairs"]):
                for side, member in enumerate(pair):
                    if (i > 0 and i % 2 == side) != ("relay" in member):
                        raise ValueError("unexpected relay")
                    if "relay" in member:
                        records.append(member["relay"])
            result.append(dict(method=method, width=width, profile=profile, **summarize(records)))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    print(json.dumps(describe(json.loads(cli.parse_args().report.read_bytes())), sort_keys=True))
