"""Check sharded file traffic from the registered group schedule."""
import argparse
import csv
from collections import OrderedDict
from pathlib import Path

from . import adaptive, evidence as e


def expected(index, rule, slots):
    # The disk fits every distinct key. The 256 scan groups fit history,
    # but not RAM. No scan repeats during the first pass.
    admitted = set()
    ram = OrderedDict()
    source = hot = reads = 0
    for j in range(512):
        for scan, key in [(False, (j+60+index) % 32), (True, 32+(j+1020+index) % 256)]:
            if key in ram:
                ram.move_to_end(key)
                continue
            if key in admitted:
                reads += 1
            else:
                source += 1
                hot += not scan
            if not scan or rule == "Lru" or (rule != "Bypass" and j >= 256):
                ram[key] = None
                if len(ram) > slots:
                    ram.popitem(last=False)
                admitted.add(key)
    return dict(requests=65536, source=source*64, hot=hot*64, reads=reads*64,
                writes=len(admitted)*64, copies=len(ram)*64, length=len(admitted)*524288)


def audit(lines, mib):
    e.require(mib in (512, 1024, 2048, 4096, 8192), "unsupported budget")
    rd = csv.DictReader(lines)
    e.require(rd.fieldnames == ("mib rule shard ram allocation source_bytes requests source hot "
                                "reads writes copies length").split(), "schema")
    n = mib//128
    summary = {}
    layout = None
    for rule in adaptive.RULES:
        totals = {}
        for i in range(n):
            line = next(rd, {})
            e.require(line.pop("rule", "") == rule, "missing or reordered trial")
            row = {k: int(v) for k, v in line.items()}
            e.require((row.pop("mib"), row.pop("shard")) == (mib, i), "shard")
            ram, reserved = row.pop("ram"), row.pop("allocation")
            e.require(145*64 <= ram < 256*64 and ram % 64 == 0
                      and ram*8192 < reserved <= 126*2**20, "RAM budget")
            e.require(layout in (None, (ram, reserved)), "layout drift")
            layout = ram, reserved
            e.require(row.pop("source_bytes") == 32+40960*8200
                      and row == expected(i, rule, ram//64), "file recount")
            for k, v in row.items():
                totals[k] = totals.get(k, 0)+v
        summary[rule] = totals
    writes = sum(t["writes"] for t in summary.values())*8192
    fixture = n*(32+40960*8200)
    e.require(next(rd, None) is None and writes+fixture < n*770*2**20, "write reservation")
    return dict(mib=mib, shards=n, fixture=fixture, writes=writes, arms=summary,
                ram_pages=n*layout[0], reader_bytes=n*layout[1])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("samples", type=Path)
    cli.add_argument("mib", type=int)
    args = cli.parse_args()
    with args.samples.open(encoding="ascii") as lines:
        print(e.encode(audit(lines, args.mib)))
