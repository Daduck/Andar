"""Reconcile per-page file counters with the independent group model."""
import argparse
import csv
from pathlib import Path

from . import evidence as e
from .tiers import MIB, PAGE, GROUP, SIZE, model

HEADER = "case seed arm requests source hot reads writes duplicates length allocation".split()


def expected(mib):
    e.require(mib in (8, 128), "file budget")
    data = model(mib)
    for row in data["rows"]:
        if row["policy"] != "all":
            continue
        direct = row["direct"] // PAGE
        for arm in ("direct", "ram", "tier"):
            counts = [direct, direct//2, 0, 0, 0]
            if arm != "direct":
                counts = [row[arm][key]//PAGE for key in ("source", "hot", "reads", "writes", "duplicates")]
            length = min(counts[3]*PAGE, 2*mib*MIB)
            yield [row["case"], row["seed"], arm, direct, *counts, length]


def verify(rows, mib):
    budget = model(mib)["budget"]
    e.require(next(rows, None) == HEADER, "counter header")
    allocations, totals = {}, {}
    for expected_row, row in zip(expected(mib), rows, strict=True):
        arm = expected_row[2]
        e.require(row[:-1] == list(map(str, expected_row)), "unexpected page counters")
        size = int(row[-1])
        low = 0 if arm == "direct" else budget["ram"]*SIZE
        high = 0 if arm == "direct" else mib*MIB - budget["ram"]*GROUP*128
        e.require(low <= size <= high and size == allocations.setdefault(arm, size), "allocation")
        total = totals.setdefault(arm, dict(payload=0, source_records=0, writes=0, reads=0))
        total["payload"] += expected_row[4]*PAGE
        total["source_records"] += expected_row[4]*(PAGE+8)
        total["writes"] += expected_row[7]*PAGE
        total["reads"] += expected_row[6]*PAGE
    e.require(allocations["tier"] > allocations["ram"], "missing directory")
    return dict(mib=mib, rows=75, allocation=allocations, totals=totals)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mib", type=int, choices=(8, 128))
    cli.add_argument("file", type=Path)
    args = cli.parse_args()
    with args.file.open(newline="") as stream:
        print(e.encode(verify(csv.reader(stream, strict=True), args.mib)))
