"""Allowlisted E7 projection. All elapsed times use the coordinator clock."""
import json
import re

from . import endurance_view, evidence as e, scale_plan as plan


def arm(db, size, start, through, labels, spans):
    stop = min(through, start+plan.WINDOW)
    elapsed = max(0, stop-start)
    work = {n: v for n, v in spans.items() if n.startswith(f"scale-w{size}-")}
    workers = []
    for alias in plan.HOSTS[:size]:
        rows = [v for v in work.values() if v[2] == alias]
        busy = sum(max(0, min(stop, b or stop)-max(start, a)) for a, b, _ in rows)
        workers.append(dict(machine=labels[alias], busy=busy, idle=elapsed-busy,
                            completed=sum(bool(b and b <= stop) for _, b, _ in rows),
                            **endurance_view.gaps(db, alias, start, stop)))
    completed = sum(w["completed"] for w in workers)
    return dict(size=size, elapsed=elapsed, completed=completed, workers=workers,
                rate=completed*3600/elapsed if elapsed else None,
                drain=sum(bool(b and b > stop) for _, b, _ in work.values()))


def project(db, campaigns, pool, opts):
    labels = {}
    for row, worker in zip(db.execute("SELECT alias,info FROM workers ORDER BY rowid"),
                           pool["workers"], strict=True):
        labels[row[0]] = worker["machine"]
        if row[1]:
            compiler = json.loads(row[1])["identity"]["build"]["rustc"]
            version = re.match(r"rustc (\d{1,3}\.\d{1,3}\.\d{1,3})\b", compiler)
            worker["compiler"] = "Rust " + version[1] if version else "Unrecognized compiler"
    spans = {name: (started, end, alias) for name, started, end, alias in db.execute("""
        SELECT l.name,l.started,g.at,l.alias FROM leases l LEFT JOIN ledger g
        ON l.name=g.name AND l.gen=g.gen AND g.state='accepted'
        WHERE l.state IN ('active','accepted') AND l.name != ?""", (plan.RECOVERY,))}
    seen = set()
    for c in campaigns:
        cfg = plan.definitions()[c["name"]]
        seed = cfg["seeds"][0]
        c["repeat"] = seed in seen
        seen.add(seed)
        c["unique"] = len(seen)
        c["input"] = sorted_cfg_index(seed)
    windows = [arm(db, w["size"], w["start"], w["drained"], labels, spans)
               for w in opts.get("windows", [])]
    if opts.get("arm") and not opts.get("finished"):
        observed = db.execute("SELECT max(at) FROM contacts").fetchone()[0]
        windows.append(arm(db, opts["arm"], opts["started"], observed or opts["started"], labels, spans))
    blocks = []
    for block in plan.blocks():
        names = [cfg["campaign"] for _, cfg in block]
        if all(n in spans and spans[n][1] for n in names):
            elapsed = max(spans[n][1] for n in names) - min(spans[n][0] for n in names)
            e.require(elapsed > 0)
            blocks.append(dict(size=len(dict(block)), seconds=elapsed))
    return dict(blocks=blocks, campaigns=campaigns, windows=windows, finished=bool(opts.get("finished")))


def sorted_cfg_index(seed):
    # Stable ordinal across arms without disclosing the private seed.
    return sorted({c["seeds"][0] for c in plan.definitions().values()}).index(seed)
