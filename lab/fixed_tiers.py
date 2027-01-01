"""Fixed offer control for the proportional tier simulation."""
from . import evidence as e
from .tiers import BUDGETS, GROUP, SIZE, capacity, groups, replay


def compare(mib, hot=2048, scan=49152):
    cap = capacity(mib)
    direct = 4*scan*SIZE
    rows = []
    for policy in ("all", "bypass", "second"):
        pair = []
        for disk in (0, cap["disk"]):
            counters = replay(cap["ram"], disk, groups(hot, scan, 2, 43), policy)
            e.require(counters["source"] + counters["ram_hits"] + counters["reads"] == direct
                      and counters["writes"] <= counters["source"]
                      and counters["duplicates"] <= min(cap["ram"], disk)*SIZE
                      and counters["history"] <= 2*cap["ram"]*GROUP*64
                      and counters["hot"] <= direct//2, "fixed offer")
            pair.append(counters)
        rows.append(dict(policy=policy, ram=pair[0], tier=pair[1]))
    return dict(mib=mib, budget=cap, direct=direct, rows=rows)


if __name__ == "__main__":
    print(e.encode(dict(model=True, results=[compare(m) for m in sorted((*BUDGETS, 1024))])))
