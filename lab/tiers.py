"""Deterministic group model of an inclusive disposable tier. No file or device timing."""
from collections import OrderedDict
from statistics import median

from . import evidence as e

MIB = 1 << 20
PAGE = 8192
GROUP = 64
SIZE = PAGE*GROUP
BUDGETS = (128, 512, 2048, 4096, 8192, 16384)
CASES = {"once": (3, 1), "ram": (1, 2), "disk": (3, 2), "over": (5, 2), "reuse": (3, 3)}


def capacity(mib):
    raw = mib*MIB
    disk_slots = 2*raw//SIZE
    ram_slots = (raw-MIB-disk_slots*GROUP*96)//(SIZE+GROUP*(96+128))
    metadata = (ram_slots*224+disk_slots*96)*GROUP
    e.require(ram_slots >= 8 and ram_slots*SIZE + metadata + MIB <= raw, "tier capacity")
    return dict(ram=ram_slots, disk=disk_slots, metadata=metadata,
                scratch=MIB, unused=raw-ram_slots*SIZE-metadata-MIB)


def trace(ram, case, seed):
    factor, passes = CASES[case]
    yield from groups(ram//8, ram*factor//2, passes, seed)


def groups(hot, scan, passes, seed):
    for _ in range(passes):
        for i in range(scan):
            yield (i+seed) % hot, True
            yield hot + (i+seed*17) % scan, False


def touch(cache, key, limit):
    if key in cache:
        cache.move_to_end(key)
        return True
    if len(cache) == limit:
        cache.popitem(last=False)
    cache[key] = None
    return False


def simulate(ram, disk, case, seed, policy):
    return replay(ram, disk, trace(ram, case, seed), policy)


def replay(ram, disk, requests, policy):
    memory, storage, history = OrderedDict(), OrderedDict(), OrderedDict()
    source = hot = writes = reads = hits = 0
    for key, frequent in requests:
        if key in memory:
            memory.move_to_end(key)
            hits += 1
            continue
        admit = frequent or policy == "all" or (
            policy == "second" and touch(history, key, 2*ram))
        if disk and key in storage:
            storage.move_to_end(key)
            reads += 1
        else:
            source += 1
            hot += frequent
            if admit and disk:
                touch(storage, key, disk)
                writes += 1
        if admit:
            touch(memory, key, ram)
    return dict(source=source*SIZE, hot=hot*SIZE, writes=writes*SIZE, reads=reads*SIZE,
                ram_hits=hits*SIZE, duplicates=len(memory.keys() & storage.keys())*SIZE,
                history=len(history)*GROUP*64, amplification=writes/source)


def model(mib):
    budget = capacity(mib)
    ram = budget["ram"]
    rows = []
    for case, (factor, passes) in CASES.items():
        direct = ram*factor//2*passes*2*SIZE
        for seed in range(43, 48):
            for policy in ("all", "bypass", "second"):
                pair = [simulate(ram, disk, case, seed, policy) for disk in (0, budget["disk"])]
                for arm in pair:
                    e.require(arm["source"]+arm["reads"]+arm["ram_hits"] == direct
                              and arm["writes"] <= arm["source"] and arm["duplicates"] <= ram*SIZE
                              and arm["history"] <= 2*ram*GROUP*64, "byte accounting")
                a, b = pair
                rows.append(dict(case=case, seed=seed, policy=policy, direct=direct,
                                 ram=a, tier=b, saved_pct=100*(a["source"]-b["source"])/a["source"]))
    selected = [r for r in rows if r["case"] == "disk" and r["policy"] == "all"]
    saving = median(r["saved_pct"] for r in selected)
    passed = saving >= 20 and all(r["tier"]["hot"] <= r["ram"]["hot"]
                                  and r["tier"]["amplification"] <= 2 for r in selected)
    return dict(mib=mib, budget=budget, rows=rows, saved_pct=saving, proceed=passed)


if __name__ == "__main__":
    data = [model(mib) for mib in BUDGETS]
    print(e.encode(dict(model=True, proceed=all(row["proceed"] for row in data), results=data)))
