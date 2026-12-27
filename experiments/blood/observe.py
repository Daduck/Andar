"""Single instrumented Rust samples. Never used as timed comparison pairs."""
import argparse
import json
from pathlib import Path
import tempfile
import time

from check import invoke, require
from compare import slot, e
from order import POLICY


def observe(bench, out):
    with slot.exclusive(), tempfile.TemporaryDirectory(dir=out.parent) as tmp, \
            out.open("x", encoding="utf-8") as log:
        start = time.monotonic()
        root = Path(tmp).resolve()/"snapshot"
        invoke(bench, root.parent, "__prepare", root, "small", 42, "--snapshot")
        for workload in ("mixed", "repeat"):
            for depth in (1, 16):
                require(time.monotonic()-start < 120, "deadline")
                invoke(bench, root, "__preflight", root, "small", 42, workload, depth, POLICY)
                trace = root/"order.csv"
                row = json.loads(invoke(bench, root, "__trial", root, "small", 42, POLICY,
                                        depth, "--study", workload, trace))
                require(row["slots"] == 4047 and 0 < row["peak_rss_bytes"] < 2 << 30,
                        "unexpected resources")
                print(e.encode(dict(workload=workload, digest=e.file_hash([trace]), row=row)),
                      file=log, flush=True)
                trace.unlink()
                n = row["all"]["requests"]
                d = row["diagnosis"]
                print(workload, depth, n, d["actual"]["followers"], d["wakes"],
                      *(round(d[k]/n, 2) for k in ("wait_ns", "held_ns", "sleep_ns", "page_copies")))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("bench", type=Path)
    cli.add_argument("out", type=Path)
    args = cli.parse_args()
    observe(args.bench.resolve(strict=True), args.out)
