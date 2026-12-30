"""Replay Linux task and cgroup counters around a stock scan block."""
import re

from . import evidence as e


def snapshot(raw):
    rows = raw.decode("ascii").split("\n")
    e.require(rows.pop() == "" and len(rows) >= 3, "missing scheduler data")
    def fields(row, size):
        name, *values = row.split(" ")
        e.require(len(values) == size and
                  all(re.fullmatch(r"[0-9]{1,20}", x) for x in values), "counter")
        return name, tuple(map(int, values))

    tag, group = fields(rows[0], 4)
    e.require(tag == "group", "group counters")
    tasks = {}
    for row in rows[1:-1]:
        name, counters = fields(row, 6)
        e.require(name in ("backend", "worker") and all(counters[:3]), "task counters")
        pid, parent, start, *stats = counters
        e.require(pid not in tasks and pid != parent, "duplicate task")
        tasks[pid] = (name, parent, start, stats)
    e.require(rows[-1] == "complete" and tasks and
              sum(t[0] == "backend" for t in tasks.values()) == 1 and
              len({t[1] for t in tasks.values()}) == 1, "task set")
    return group, tasks


def difference(before, after):
    values = [b-a for a, b in zip(before, after, strict=True)]
    e.require(min(values) >= 0, "decreasing counter")
    return values


def interval(before, after, method):
    first, a = snapshot(before)
    last, b = snapshot(after)
    e.require(a.keys() == b.keys(), "task change")
    elapsed_cs, group_us, throttles, throttled_us = difference(first, last)
    e.require(elapsed_cs > 0 and group_us > 0, "empty interval")
    workers = []
    for pid, (role, parent, start, counters) in a.items():
        e.require((role, parent, start) == b[pid][:3], "task identity")
        cpu, wait, slices = difference(counters, b[pid][3])
        row = dict(cpu_ns=cpu, queue_ns=wait, slices=slices)
        if role == "backend":
            e.require(cpu > 0 and slices > 0, "idle backend")
            backend = row
        else:
            workers.append(row)
    e.require((method == "worker" and 2 <= len(workers) <= 8 and
               any(w["cpu_ns"] for w in workers)) or (method == "sync" and not workers),
              "I/O worker coverage")
    return dict(elapsed_cs=elapsed_cs, group_us=group_us, throttles=throttles,
                throttled_us=throttled_us, backend=backend, workers=workers)


def contrast(pair):
    """Signed slower-minus-faster differences. Keep SQL and block scopes separate."""
    fast, slow = sorted(pair["members"], key=lambda m: m["us"])
    a, b = fast["scheduler"], slow["scheduler"]
    gap = slow["us"]-fast["us"]

    def delta(key):
        return b["backend"][key]-a["backend"][key]

    return dict(gap_us=gap, cpu_ns=delta("cpu_ns"), queue_ns=delta("queue_ns"),
                worker_cpu_ns=sum(w["cpu_ns"] for w in b["workers"]) -
                sum(w["cpu_ns"] for w in a["workers"]),
                throttled_us=b["throttled_us"]-a["throttled_us"])


def summarize(cells):
    pairs = [p for c in cells for profile in ("stream", "cold") for p in c[profile]]
    blocks = [m["scheduler"] for p in pairs for m in p["members"]]
    e.require(len(blocks) == 48, "incomplete scheduler matrix")
    failures = [contrast(p) for p in pairs if p["noise"] > 5]
    queue_live = any(b["backend"]["queue_ns"] for b in blocks)

    def covers(key):
        return sum(d[key] >= 500*d["gap_us"] for d in failures)

    return dict(blocks=len(blocks), failures=len(failures), queue_live=queue_live,
                queue_half=covers("queue_ns") if queue_live else None,
                cpu_half=covers("cpu_ns"), throttled_blocks=sum(b["throttles"] > 0 for b in blocks))
