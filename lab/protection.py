"""4f serial screening. No file or confirmation feedback."""
from collections import defaultdict
import json
from pathlib import Path
from random import Random
import shutil
from statistics import mean
import subprocess
import sys
import time

from . import evidence as e, replica, reuse_plan, slot

SEEDS = (810101, 810103, 810107)
ARMS = ("fixed", "random", "adaptive")
FAMILIES = {"shield": (1, 2, 4, 8), "pace": (2, 4, 8, 16), "weigh": (2, 3, 4, 5)}
SPACE = [f"{family}-{values[i]}" for i in (0, 2, 1, 3) for family, values in FAMILIES.items()]


def propose(arm, seed, ranks):
    order = SPACE.copy()
    if arm == "random":
        Random(seed).shuffle(order)
    if arm != "adaptive":
        return next(n for n in order if n not in ranks)
    if len(ranks) < 3:
        return order[3 + len(ranks)]
    for parent in sorted(ranks, key=lambda n: (ranks[n], n)):
        family, k = parent.split("-")
        choices = FAMILIES[family]
        neighbors = sorted(choices, key=lambda v: abs(choices.index(v) - choices.index(int(k))))
        for v in neighbors:
            if f"{family}-{v}" not in ranks:
                return f"{family}-{v}"
    raise e.Invalid("exhausted")


def verify(name, rows):
    e.require(len(rows) == 66, "coverage")
    for cell, r in rows.items():
        workload, cap = cell.split("/")
        b = 0 if workload in ("alone", "uniform") else 32768
        e.require(r["policy"] == name and r["a_hits"] + r["a_misses"] == 100000
                  and r["b_hits"] + r["b_misses"] == b
                  and r["a_admissions"] + r["a_bypass"] == r["a_misses"]
                  and r["scan_admissions"] + r["b_bypass"] == r["b_misses"]
                  and r["source_bytes"] == (r["a_misses"] + r["b_misses"]) * 8192
                  and r["cache_bytes"] == r["metadata_and_flights_bytes"] + r["slots"] * 8192
                  and 0 <= r["cache_bytes"] <= int(cap) * 1024, "replay")


def screen(root):
    root.mkdir(parents=True, exist_ok=False)
    e.require(shutil.disk_usage(root).free > 16 * 1024**3, "disk")
    identity = e.identity()
    start = time.monotonic()
    evidence = []
    across = defaultdict(list)

    def evaluate(name, arm, deadline):
        begin = time.monotonic()
        cmd = [e.BENCH, "__reuse", name, str(seed), "transition"]
        data = [subprocess.check_output(cmd, timeout=min(120, deadline-time.monotonic()))
                for _ in range(2)]
        e.require(data[0] == data[1] and time.monotonic() <= deadline, "replay")
        rows = json.loads(data[0])
        verify(name, rows)
        path = root / f"{seed}-{arm}-{name}.json"
        path.write_bytes(data[0])
        evidence.append(dict(seed=seed, arm=arm, name=name, digest=e.digest(rows),
                             seconds=time.monotonic()-begin))
        return rows

    for i, seed in enumerate(SEEDS):
        controls = {n: evaluate(n, "control", start+3600) for n in replica.POLICIES}
        known = {}
        for arm in ARMS[i:]+ARMS[:i]:
            ranks = {}
            deadline = min(time.monotonic()+300, start+3600)
            for _ in range(6):
                name = propose(arm, seed, ranks)
                rows = evaluate(name, arm, deadline)
                e.require(known.setdefault(name, rows) == rows, "replay")
                ranks[name], _ = reuse_plan.evaluate(rows, controls)
                evidence[-1].update(rank=ranks[name])
            print(seed, arm, min(ranks, key=lambda n: (ranks[n], n)), flush=True)
        for name, rows in known.items():
            across[name].append(reuse_plan.evaluate(rows, controls)[0])
    eligible = {n: tuple(map(mean, zip(*r))) for n, r in across.items() if len(r) == len(SEEDS)}
    chosen = [min((n for n in eligible if n.startswith(f+"-")), key=lambda n: (eligible[n], n))
              for f in FAMILIES]
    (root / "screen.json").write_text(e.encode(dict(identity=identity, runs=evidence,
                chosen=chosen, seconds=time.monotonic()-start)), encoding="utf-8")
    print("Frozen candidates", *chosen)


if __name__ == "__main__":
    with slot.exclusive():
        screen(Path(sys.argv[1]))
