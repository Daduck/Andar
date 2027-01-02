"""Size a hypothetical full copy from an already verified forwarding report."""
import argparse
import json
from pathlib import Path

from .check_stock import require


def volume(cell, profile):
    """Count timed heap completions only. A shared hit supplies no copy."""
    reads = hits = first = ranges = largest = 0
    pairs = cell[profile]["pairs"]
    require(len(pairs) == 6 and all(len(p) == 2 for p in pairs), "pair count")
    for i, pair in enumerate(pairs):
        for side, row in enumerate(pair):
            expected = i > 0 and i % 2 == side
            require(row["mapped"] is expected and ("relay" in row) == expected, "assignment")
            if not expected:
                continue
            counts = row["profile"]
            require(row["relay"]["live_scans"] == len(counts) == 32, "scan count")
            require(all(type(n) is int and 0 <= n <= 4425 for n in counts)
                    and sum(counts) == row["reads"] == 4425*32-row["hits"], "page count")
            for n, bins in zip(counts, row["histograms"], strict=True):
                require(len(bins) == cell["width"]//8
                        and all(type(v) is int and v >= 0 for v in bins)
                        and sum(j*v for j, v in enumerate(bins, 1)) == n, "completion widths")
                ranges += sum(bins)
                for j, v in enumerate(bins, 1):
                    if v:
                        largest = max(largest, j)
            first += sum(counts[:8])
            reads += row["reads"]
            hits += row["hits"]
    return dict(method=cell["method"], width=cell["width"], profile=profile, scans=160,
                reads=reads, hits=hits, ranges=ranges, max_pages=largest,
                first_eight=first, later=reads-first, copy_bytes=reads*8192)


def describe(report):
    expected = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    require([(c["method"], c["width"]) for c in report["cells"]] == expected, "matrix")
    return [volume(cell, k) for cell in report["cells"] for k in ("stream", "cold")]


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    args = cli.parse_args()
    print(json.dumps(describe(json.loads(args.report.read_bytes())), sort_keys=True))
