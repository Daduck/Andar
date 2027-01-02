"""Independent tiny LRU oracle and holdout scoring for the 6b.1 group model."""
import argparse
import csv
from collections import Counter
from pathlib import Path
from statistics import median

from . import evidence as e

CASES = ("once", "repeat", "rotate", "competition")
RULES = ("Lru", "Bypass", "Second", "Adaptive")
BUDGETS = [(m, d) for m in (128, 512, 1024, 2048, 4096, 8192, 16384) for d in (0, 2*m)]
BUDGETS += [(2048, 10240), (4096, 8192), (8192, 4096)]
COUNTS = ("requests source points point_source hits reads writes fills wrong unused missed "
          "ram_evictions disk_evictions").split()


def capacity(mib, ssd):
    disk = 2*ssd
    left = (mib-1)*2**20 - disk*64*96
    ram = left//(2**19+64*224+128)
    e.require(ram > 0, "metadata exceeds RAM")
    return ram, disk


def tiny(case, seed, rule, ram, disk):
    """Lists in oldest-first order. No dependency on the arena implementation."""
    split = case == "competition"
    n = 2 if split else 1
    cycle = [(i+17*seed) % 48 for i in range(48)]
    scans = cycle if case == "once" else cycle+cycle
    if case == "rotate":
        scans = cycle+cycle[::-1]+cycle[:24]
    trace = []
    pos = seed
    for i, block in enumerate(scans):
        if split and not i % 8:
            trace.append((2, 15))
        else:
            trace.append((1, pos % (16-split)))
            pos += 7919
        trace.append((1, 16+block))
    histories = {i: [] for i in range(1, n+1)}
    repeat = Counter()
    rows = [Counter() for _ in histories]
    memory, storage = [], []

    def touch(items, limit):
        if key in items:
            items.remove(key)
        items.append(key)
        if len(items) > limit:
            items.pop(0)
            return 1
        return 0

    for j, key in enumerate(trace):
        tenant, page = key
        t = rows[tenant-1]
        point = page < 16
        flip = (seed+j) % 31 == 0
        scan = (not point) ^ flip
        t["wrong"] += flip
        t["requests"] += 1
        t["points"] += point
        admit = not scan or rule == "Lru"
        if scan:
            again = key in histories[tenant]
            touch(histories[tenant], 2*ram//n)
            repeat[tenant] = 8 if again else repeat[tenant]-1
            if rule == "Second":
                admit = again
            elif rule == "Adaptive":
                admit = repeat[tenant] > 0
        if key in memory:
            touch(memory, ram)
            t["hits"] += 1
            continue
        if key in storage:
            touch(storage, disk)
            t["reads"] += 1
        else:
            t["source"] += 1
            t["point_source"] += point
            if admit and disk:
                t["disk_evictions"] += touch(storage, disk)
                t["writes"] += 1
        if admit:
            t["ram_evictions"] += touch(memory, ram)
            t["fills"] += 1
            t["unused"] += key not in trace[j+1:]
        else:
            t["missed"] += key in trace[j+1:]
    return rows, len(set(memory) & set(storage))


def parse(lines, small=False, *, rotation=False):
    data = {}
    rd = csv.reader(lines)
    e.require(next(rd) == "case seed mib ssd ram disk rule copies tenant".split()+COUNTS, "schema")
    for case in CASES:
        for seed in (range(60, 66) if rotation else range(54, 60)):
            for m, d in ([(5, 0), (5, 9)] if small else BUDGETS):
                ram, disk = capacity(m, d)
                for rule in RULES:
                    tenants = []
                    copies = None
                    for i in range(1, 3 if case == "competition" else 2):
                        row = next(rd, [])
                        e.require(len(row) == len(COUNTS)+9 and
                                  row[:7] == list(map(str, (case, seed, m, d, ram, disk, rule)))
                                  and row[8] == str(i), "order")
                        t = dict(zip(COUNTS, map(int, row[9:]), strict=True))
                        e.require(all(0 <= v <= t["requests"] for v in t.values())
                                  and t["requests"] == t["hits"]+t["source"]+t["reads"]
                                  and t["point_source"] <= min(t["points"], t["source"])
                                  and t["writes"] <= t["source"] and t["unused"] <= t["fills"]
                                  and t["fills"]+t["missed"] <= t["requests"]-t["hits"], "counts")
                        e.require(copies in (None, int(row[7])), "copies")
                        copies = int(row[7])
                        tenants.append(t)
                    totals = {k: sum(t[k] for t in tenants) for k in COUNTS}
                    count = (48 if small else 49152)*dict(once=2, repeat=4, rotate=5, competition=4)[case]
                    e.require(totals["requests"] == count == totals["points"]*2
                              and totals["wrong"] == (seed+count-1)//31-(seed-1)//31
                              and totals["ram_evictions"] == max(0, totals["fills"]-ram)
                              and totals["disk_evictions"] == max(0, totals["writes"]-disk)
                              and 0 <= copies <= min(disk, ram, totals["writes"], totals["fills"])
                              and (disk or not totals["reads"]+totals["writes"]), "budget or offer")
                    if small:
                        expected, overlap = tiny(case, seed, rule, ram, disk)
                        e.require(overlap == copies and all(t[k] == r[k] for t, r in zip(tenants, expected)
                                                           for k in COUNTS), "oracle disagreement")
                    key = m, d, case, seed, rule
                    result = dict(**totals, copies=copies, tenants=tenants,
                                  amplification=totals["writes"]/totals["source"])
                    # 4/8 is both a proportional budget and a 12 GiB split.
                    e.require(key not in data or data[key] == result, "inconsistent shared split")
                    data[key] = result
    e.require(next(rd, None) is None, "trailing record")
    return data


def cost(row, price):
    return (price*row["source"]+row["writes"]+row["reads"])/2


def score(data, m, d, price):
    def row(case, seed, rule):
        return data[m, d, case, seed, rule]

    holdout = range(55, 60)
    mixed = {rule: [sum(cost(row(c, s, rule), price) for c in CASES) for s in holdout]
             for rule in RULES}
    fixed = min(RULES[:-1], key=lambda r: sum(mixed[r]))
    gain = median(100*(a-b)/a for a, b in zip(mixed[fixed], mixed["Adaptive"]))
    details = {}
    worst = hotter = 0
    for case in CASES:
        regrets = []
        for seed in holdout:
            a = row(case, seed, fixed)
            b = row(case, seed, "Adaptive")
            worst = max(worst, 100*(cost(b, price)-cost(a, price))/cost(a, price))
            hotter += sum(t["point_source"] > u["point_source"]
                          for t, u in zip(b["tenants"], a["tenants"], strict=True))
            best = min(cost(row(case, seed, r), price) for r in RULES[:-1])
            regrets.append(100*(cost(b, price)-best)/best)
        details[case] = dict(median_regret=median(regrets), worst_regret=max(regrets))
    return dict(mib=m, ssd=d, price=price, fixed=fixed, gain=gain, worst=worst,
                more_point_misses=hotter, regret=details, costs=mixed,
                passed=gain >= 5 and not hotter and worst <= 5)


def rotation_score(data, m, d, price):
    savings, terminal, extra_points, worst = [], 0, 0, 0
    for case in CASES:
        for seed in range(61, 66):
            a, b = (data[m, d, case, seed, r] for r in ("Adaptive", "Second"))
            gain = 100*(cost(a, price)-cost(b, price))/cost(a, price)
            worst = max(worst, -gain)
            extra_points += sum(y["point_source"] > x["point_source"]
                                for x, y in zip(a["tenants"], b["tenants"], strict=True))
            if case == "rotate":
                savings.append(gain)
                terminal += b["unused"]-a["unused"]
    return dict(mib=m, ssd=d, price=price, gain=median(savings), terminal_delta=terminal,
                more_point_misses=extra_points, worst=worst,
                supports=terminal < 0 and median(savings) > 0)


def losses(data):
    """Diagnose the original mix against its fixed winner, never reselect per case."""
    rows = [score(data, m, d, price) for m, d in dict.fromkeys(BUDGETS) for price in (1, 4)]
    cases = {}
    for case in CASES:
        more = Counter()
        for row in rows:
            pairs = []
            for seed in range(55, 60):
                key = row["mib"], row["ssd"], case, seed
                pairs.append((data[key+(row["fixed"],)], data[key+("Adaptive",)]))
            prices = [(cost(a, row["price"]), cost(b, row["price"])) for a, b in pairs]
            more["cost"] += sum(b-a for a, b in prices) > 0
            more["over_limit"] += any(100*b > 105*a for a, b in prices)
            for name in ("source", "point_source", "writes", "unused"):
                more[name] += sum(b[name]-a[name] for a, b in pairs) > 0
        cases[case] = dict(more)
    return dict(comparisons=len(rows), reference=dict(Counter(r["fixed"] for r in rows)),
                missed_gain=sum(r["gain"] < 5 for r in rows),
                over_limit=sum(r["worst"] > 5 for r in rows),
                point_veto=sum(r["more_point_misses"] > 0 for r in rows), cases=cases)


def audit(lines, small=False):
    data = parse(lines, small)
    if small:
        return dict(oracle=len(data))
    scores = [score(data, m, d, p) for m, d in dict.fromkeys(BUDGETS) for p in (1, 4)]
    return dict(model=True, comparisons=scores, passed=all(r["passed"] for r in scores),
                rows=[dict(mib=m, ssd=d, case=c, seed=s, rule=r, **v)
                      for (m, d, c, s, r), v in data.items()])


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("samples", type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--tiny", action="store_true")
    mode.add_argument("--losses", action="store_true", help="diagnose the full model")
    cli.add_argument("--rotation", action="store_true", help="use the new rotation diagnostic seeds")
    args = cli.parse_args()
    if args.rotation and args.losses:
        cli.error("--losses requires the original seeds")
    with args.samples.open(encoding="ascii") as lines:
        if args.rotation:
            data = parse(lines, args.tiny, rotation=True)
            print(e.encode(dict(oracle=len(data)) if args.tiny else [
                rotation_score(data, m, d, p) for m, d in dict.fromkeys(BUDGETS) for p in (1, 4)]))
        else:
            print(e.encode(losses(parse(lines)) if args.losses else audit(lines, args.tiny)))
