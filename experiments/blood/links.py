"""One-variable Rust diagnostic. Keep these records out of the language comparison."""
import argparse
import json
from pathlib import Path
import tempfile
import time

from check import invoke, require
from compare import e, member, rust_metrics, slot
from lab import language, paired
from order import POLICY


def study(reference, candidate, out, mechanism):
    engines = (reference, candidate)
    started = time.monotonic()
    pins = [json.loads(invoke(exe, out.parent, "identity")) for exe in engines]
    require(all(p["profile"] == "release" for p in pins) and
            all(pins[0][k] == pins[1][k] for k in ("lock", "rustc", "arch", "os")), "release")
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp, out.open("x", encoding="utf-8") as log:
        root = Path(tmp).resolve() / "data"
        invoke(reference, root.parent, "__prepare", root, "small", 42, "--snapshot")
        for workload in ("mixed", "repeat"):
            for depth in (1, 16):
                allocation = [json.loads(invoke(engine, root, "__preflight", root, "small", 42,
                                                workload, depth, POLICY))[POLICY] for engine in engines]
                require(all(count == 4047 for _, count in allocation) and
                        allocation[1][0]-allocation[0][0] == {"links": -32376, "handles": 120}[mechanism], "layout")
                trace = (root / "mixed.trace").read_bytes()
                rows = {}
                for stage, pair, side, _ in language.schedule():
                    index = ((0, 0), (1, 1), (0, 1))[stage][side]
                    command = [engines[index], "__epochs", root, "42", POLICY, str(depth), workload, "1", "0"]
                    raw, cpu = member(command, root, started+300)
                    result = rust_metrics(raw, trace, depth, 4047)
                    result["values"]["cpu_seconds"] = cpu
                    require(result["bytes"] == allocation[index][0] and
                            0 < result["values"]["peak_rss_bytes"] <= 2 << 30, "resources")
                    print(e.encode(dict(result, workload=workload, depth=depth, stage=stage, pair=pair,
                                        side=side, index=index, binary=pins[index]["binary_sha256"])),
                          file=log, flush=True)
                    rows[stage, pair, side] = result["values"]
                if depth == 1:
                    require(len({v["file_bytes"] for v in rows.values()}) == 1, "serial drift")
                scores = {}
                for metric in ("requests_per_second", "A_p99_ns", "cpu_seconds", "file_bytes"):
                    groups = [[e.improvement(rows[s, i, 0][metric], rows[s, i, 1][metric],
                                             metric == "requests_per_second") for i in range(5)]
                              for s in range(3)]
                    values = [paired.statistics(groups[-1], noise, depth == 1 and metric == "file_bytes")
                              for noise in groups[:2]]
                    require(all(v["tolerance"] is not None for v in values), "controls")
                    scores[metric] = max(values, key=lambda x: x["tolerance"])
                print(e.encode(dict(workload=workload, depth=depth, allocation=allocation, scores=scores)),
                      flush=True)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("reference", "candidate", "out"):
        cli.add_argument(name, type=Path)
    cli.add_argument("--mechanism", choices=("links", "handles"), default="links")
    args = cli.parse_args()
    with slot.exclusive():
        study(args.reference.resolve(), args.candidate.resolve(), args.out.resolve(), args.mechanism)
