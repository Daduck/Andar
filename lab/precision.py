"""Protocol 2. Choose duration using baseline data alone."""

import os
from pathlib import Path
from statistics import median

from . import paired, search_plan as plan

LENGTHS = (1, 4, 16)
GOALS = {"A_requests_per_second": 3, "A_p99_ns": 5}


def busy_ticks():
    """OS-wide busy and total ticks including the benchmark. No process names."""
    if os.name == "nt":
        import ctypes as c
        idle, kernel, user = (c.c_uint64() for _ in range(3))
        if c.windll.kernel32.GetSystemTimes(c.byref(idle), c.byref(kernel), c.byref(user)):
            total = kernel.value + user.value
            return total - idle.value, total
    elif Path("/proc/stat").exists():
        with open("/proc/stat", encoding="ascii") as f:
            ticks = list(map(int, f.readline().split()[1:9]))
        return sum(ticks) - ticks[3] - ticks[4], sum(ticks)
    return None


def load_between(before, after):
    if before and after and after[1] > before[1]:
        busy = 100 * (after[0] - before[0]) / (after[1] - before[1])
        if 0 <= busy <= 100:
            return busy
    return None


def bands(pairs):
    return {m: paired.statistics(ds, ds)["tolerance"]
            for m in GOALS for ds in [plan.deltas(pairs, m)]}


def ratio(pairs):
    limits = bands(pairs)
    return max(limits[m] / target for m, target in GOALS.items())


def choose(groups):
    scores = {n: ratio(pairs) for n, pairs in groups.items()}
    return min((n for n in scores if scores[n] <= 1),
               default=min(scores, key=lambda n: (scores[n], n)))


def ladder(source, depth, diagnostics, research=False):
    base = dict(seed=42, source=source, workload="mixed", profile="small", depth=depth, version=2)
    if research:
        base["research"] = True
    proof = yield dict(base, stage="preflight", names=["lru"])
    arms = {n: [] for n in LENGTHS}
    base.update(**proof, candidate="lru", reference="lru")
    for i in range(9):
        if i == 5 and all(ratio(group) <= 1 for group in arms.values()):
            break
        for offset in range(3):
            n = LENGTHS[(offset+i) % 3]
            job = dict(base, stage="precision", epochs=n, repeat=i, candidate_first=bool(i % 2))
            arms[n].append((yield job))
    if diagnostics:
        for i in range(5):
            yield dict(base, stage="settling", epochs=4, settled=True, repeat=i,
                       candidate_first=bool(i % 2))
            yield dict(base, stage="overhead", repeat=i, candidate_first=bool(i % 2))
    return choose(arms)


def schedule():
    yield dict(stage="control", candidate="lru")
    source = yield dict(stage="snapshot", seed=42)
    for depth in (1, 16, 4):
        yield from ladder(source, depth, True)


def drift(members, metric):
    """Signed change in absolute levels between early and late pairs."""
    from .evidence import improvement
    if len(members) < 4:
        return None
    n = len(members) // 4 * 2
    key = metric.removeprefix("A_")
    return improvement(median(r["A"][key] for r in members[:n]),
                       median(r["A"][key] for r in members[-n:]), key.endswith("per_second"))


def summary(journal):
    from .search_report import verify_pair
    result = []
    for depth in (1, 16, 4):
        groups = {}
        for (job, pair, _, utc), attempt in zip(journal.results, journal.accepted_ids):
            stage = job["stage"]
            if job.get("depth") != depth or stage not in ("precision", "settling", "overhead"):
                continue
            verify_pair(job, pair)
            key = stage, job.get("epochs", 1)
            groups.setdefault(key, []).append((pair, journal.load[attempt], utc))
        for (stage, n), group in groups.items():
            pairs, loads, times = zip(*group)
            busy = [v for v in loads if v is not None]
            members = [r for pair in pairs for r in pair.values()]
            row = dict(depth=depth, stage=stage, epochs=n, count=len(group), utc=times[-1],
                       seconds=median(r["seconds"] for r in members),
                       warm=median(r["warm_seconds"] for r in members),
                       load=median(busy) if busy else None, bands=bands(pairs),
                       effects={m: median(plan.deltas(pairs, m)) for m in GOALS},
                       byOrder={m: [median(seq) if seq else None for seq in
                                  (plan.deltas(pairs, m)[i::2] for i in range(2))] for m in GOALS})
            row["drift"] = {m: drift(members, m) for m in GOALS}
            row["peak"] = max((r["peak_rss_bytes"] or 0) for r in members)
            result.append(row)
    return result
