"""Replay stock scans in fixed groups, retaining newly observed worker lifetimes."""
from . import evidence as e, scheduler

EDGES = (0, 8, 16, 24, 32)


def verify_masks(raw, placement):
    """Validate every task mask in the second census before decoding the fence."""
    e.require(placement in ("free", "split"), "placement")
    clean = []
    for line in raw.splitlines(keepends=True):
        if line.startswith(b"verify "):
            left, _, mask = line.rpartition(b" ")
            target = b"2" if left.startswith(b"verify backend ") else b"3"
            e.require(mask == (b"0-3" if placement == "free" else target)+b"\n", "CPU mask")
            line = left+b"\n"
        clean.append(line)
    return b"".join(clean)


def boundary(raw, edge, method, *, modes=False, fenced=False, reads=False):
    body, sep, close = raw.partition(b"complete\n")
    group, tasks = scheduler.snapshot(body+sep, modes=modes, reads=reads)
    if fenced:
        records = close.splitlines(keepends=True)
        checks = [f"verify {role} {pid} {parent} {start}\n".encode()
                  for pid, (role, parent, start, _) in tasks.items()]
        e.require(records and sorted(records[:-1]) == sorted(checks), "worker census changed")
        prefix, _, released = records[-1].rpartition(b" ")
        e.require(released.endswith(b"\n") and released[:-1].isdigit(), "release tick")
        close = prefix+b"\n"
    tick = close.removeprefix(f"boundary {edge} 100 ".encode()).removesuffix(b"\n")
    e.require(tick.isdigit() and close == f"boundary {edge} 100 ".encode()+tick+b"\n"
              and group[0] <= int(tick), "snapshot boundary")
    e.require((method == "worker" and 3 <= len(tasks) <= 9) or
              (method == "sync" and len(tasks) == 1), "worker count")
    e.require(all(t[2] <= group[0] for t in tasks.values()), "task born inside snapshot")
    if fenced:
        e.require(int(released) > int(tick), "same-tick release")
    return group, tasks, int(tick), int(released) if fenced else int(tick)


def series(raw, method, times, *, modes=False, diagnose_ties=False, fenced=False, reads=False, resident=False):
    e.require(len(raw) == 5 and len(times) == 32, "group matrix")
    e.require(not reads or (fenced and modes), "unfenced read counters")
    shots = [boundary(data, n, method, modes=modes, fenced=fenced, reads=reads)
             for data, n in zip(raw, EDGES)]
    # Private PIDs never enter the report. Allocate stable ordinals by first sight.
    ids = {}
    rows = []
    for i, ((first, a, closed, released), (last, b, _, _)) in enumerate(zip(shots, shots[1:])):
        e.require(a.keys() <= b.keys() and released < last[0], "lost task or overlapping snapshots")
        elapsed, cpu, count, throttled = scheduler.difference(first, last)
        e.require(cpu > 0, "empty group")
        row = dict(first=EDGES[i]+1, elapsed_cs=elapsed, group_us=cpu, throttles=count,
                   throttled_us=throttled, workers=[], births=[])
        for pid, (role, parent, start, stats) in sorted(b.items()):
            if pid in a:
                e.require(a[pid][:3] == (role, parent, start), "changed task identity")
                run, wait, slices, *ticks = scheduler.difference(a[pid][3], stats)
            else:
                e.require(role == "worker" and (start > closed or
                          (modes and diagnose_ties and not fenced and start == closed)), "ambiguous worker birth")
                run, wait, slices, *ticks = stats
            counters = dict(cpu_ns=run, queue_ns=wait, slices=slices)
            if modes:
                counters.update(user_ticks=ticks[0], kernel_ticks=ticks[1])
            if reads:
                counters.update(calls=ticks[2], returned=ticks[3], voluntary=ticks[4],
                                involuntary=ticks[5])
            if role == "backend":
                e.require(run > 0 and slices > 0, "idle backend")
                row["backend"] = counters
            else:
                counters["id"] = ids.setdefault(pid, len(ids)+1)
                if pid in a:
                    row["workers"].append(counters)
                else:
                    counters["start_cs"] = None if start == closed else start-first[0]
                    row["births"].append(counters)
        if times[0] is not None:
            row["us"] = sum(times[8*i:8*i+8])
            e.require(0 < row["us"] <= (elapsed+1)*10000, "group SQL duration")
        rows.append(row)
    if method == "worker" and not resident:
        e.require(any(w["cpu_ns"] for r in rows for w in r["workers"]+r["births"]),
                  "no worker activity")
    return rows


def compare(pair):
    left, right = pair["members"]
    diff = right["us"]-left["us"]
    sign = 1 if diff >= 0 else -1
    changes = [sign*(b["us"]-a["us"]) for a, b in zip(left["groups"], right["groups"], strict=True)]
    e.require(len(changes) == 4 and sum(changes) == abs(diff), "group reconciliation")
    return dict(delta_us=changes, above_limit=20*abs(diff) > left["us"],
                births=sum(len(r["births"]) for m in pair["members"] for r in m["groups"]))


def summary(cells):
    rows = [compare(p) for c in cells for profile in ("stream", "cold") for p in c[profile]]
    e.require(len(rows) == 24, "missing pairs")
    failures = [r for r in rows if r["above_limit"]]
    early = sum(2*r["delta_us"][0] >= sum(r["delta_us"]) for r in failures)
    return dict(failures=len(failures), first_half=early, majority=2*early > len(failures),
                births=sum(r["births"] for r in rows),
                pairs_with_births=sum(bool(r["births"]) for r in rows),
                failures_with_births=sum(bool(r["births"]) for r in failures))
