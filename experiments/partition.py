"""Run one preassigned sensitivity slice from a clean native study checkout."""
import argparse
import json
from pathlib import Path
import shutil
import subprocess
import sys
import time

# The analysis checkout can be newer than the two locked measurement trees.
# Use the operator's current checkout for all measurement code and binaries.
sys.path.insert(0, str(Path.cwd()))
from lab import evidence as e, protection as p, replica, reuse_plan, slot

SEED = replica.DEVELOPMENT
ASSIGN = {"north": (0, 2), "south": (1, 3)}


def run(host, root):
    root.mkdir(parents=True, mode=0o700, exist_ok=False)
    identity = e.identity()
    e.require(shutil.disk_usage(root).free >= 16*1024**3, "disk")
    start = time.monotonic()
    candidates = [f"{family}-{levels[i]}" for family, levels in p.FAMILIES.items()
                  for i in ASSIGN[host]]
    data = {}
    for name in (*replica.POLICIES, *candidates):
        cmd = [e.BENCH, "__reuse", name, str(SEED), "transition"]
        first, second = [subprocess.check_output(cmd, timeout=min(120, 300+start-time.monotonic()))
                         for _ in range(2)]
        e.require(first == second and time.monotonic()-start <= 300, "replay")
        rows = data[name] = json.loads(first)
        p.verify(name, rows)
        (root / f"{name}.json").write_bytes(first)
    controls = {n: {k: {m: v for m, v in row.items()
                        if m not in ("cache_bytes", "metadata_and_flights_bytes")}
                    for k, row in data[n].items()} for n in replica.POLICIES}
    public = dict(side=host, controls=e.digest(controls), digest=e.digest(data),
                  seconds=time.monotonic()-start,
                  ranks={n: reuse_plan.evaluate(data[n], data)[0] for n in candidates})
    (root / "manifest.json").write_text(e.encode(dict(identity=identity, summary=public)),
                                        encoding="utf-8")
    print(e.encode(public))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("host", choices=ASSIGN)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        run(args.host, args.root)
