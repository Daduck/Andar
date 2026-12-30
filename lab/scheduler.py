"""Replay Linux task and cgroup counters around a stock scan block."""
import re

from . import evidence as e


def snapshot(raw, *, modes=False, reads=False):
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
        name, counters = fields(row, 12 if reads else 8 if modes else 6)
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


def interval(before, after, method, *, diagnose_growth=False):
    first, a = snapshot(before)
    last, b = snapshot(after)
    grew = a.keys() < b.keys()
    if grew and diagnose_growth:
        e.require(method == "worker" and 3 <= len(a) < len(b) <= 9 and
                  all(b[pid][0] == "worker" for pid in b.keys()-a.keys()), "worker growth")
    else:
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
    result = dict(elapsed_cs=elapsed_cs, group_us=group_us, throttles=throttles,
                  throttled_us=throttled_us, backend=backend, workers=workers)
    if grew:
        # A late worker has no initial snapshot. Never impute a zero baseline.
        result.update(workers=None, worker_counts=[len(a)-1, len(b)-1])
    return result


def contrast(pair):
    """Signed slower-minus-faster differences. Keep SQL and block scopes separate."""
    fast, slow = sorted(pair["members"], key=lambda m: m["us"])
    a, b = fast["scheduler"], slow["scheduler"]
    gap = slow["us"]-fast["us"]

    def delta(key):
        return b["backend"][key]-a["backend"][key]

    return dict(gap_us=gap, cpu_ns=delta("cpu_ns"), queue_ns=delta("queue_ns"))


def summarize(cells):
    pairs = [p for c in cells for profile in ("stream", "cold") for p in c[profile]]
    blocks = [m["scheduler"] for p in pairs for m in p["members"]]
    e.require(len(blocks) == 48, "incomplete scheduler matrix")
    failures = [contrast(p) for p in pairs if p["noise"] > 5]
    queue_live = any(b["backend"]["queue_ns"] for b in blocks)

    def covers(key):
        return sum(d[key] >= 500*d["gap_us"] for d in failures)

    result = dict(blocks=len(blocks), failures=len(failures), queue_live=queue_live,
                  queue_half=covers("queue_ns") if queue_live else None,
                  cpu_half=covers("cpu_ns"), throttled_blocks=sum(b["throttles"] > 0 for b in blocks))
    missing = sum(b.get("workers", []) is None for b in blocks)
    if missing:
        result["incomplete_workers"] = missing
    return result


def prepare_probe(root, prior, archive):
    from . import capture, isolated, pressure
    ref = pressure.read(prior/"request.json")
    packet = archive.read_bytes()
    e.require(ref["build"] == pressure.read(prior/"build.json") and
              ref["build"]["image"] == pressure.IMAGE and
              capture.inspect_packet(packet, ref["original"]) == ref["candidate"], "probe packet")
    isolated.prepare(root)
    sample = (e.ROOT/"bench/observer/scheduler.sh").read_text()
    setup = "cat >scheduler.sh <<'SCRIPT'\n"+sample+"\nSCRIPT\n"+r"""
tar xf -
sha256sum --check builds >&2
export PATH="$PWD/local/bin:$PATH" LD_LIBRARY_PATH="$PWD/local/lib" PGDATA="$PWD/db" PGHOST=/tmp
initdb --auth=trust --no-sync >/dev/null
"""
    return setup, packet


def probe(root, prior, archive):
    """Check counter movement before scheduling a study. Never run EXPLAIN here."""
    from . import isolated
    setup, packet = prepare_probe(root, prior, archive)
    script = setup+r"""
pg_ctl -s -w -l server.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=16MB -c autovacuum=off -c max_parallel_workers_per_gather=0 -c io_method=worker" start
psql -X -v ON_ERROR_STOP=1 -Atq postgres <<'SQL'
create table test as select i from generate_series(1,600000) as i;
SELECT pg_backend_pid() AS scan_pid \gset
\setenv SCAN_PID :scan_pid
select sum(i) from test \g /dev/null
\! bash scheduler.sh > before
select sum(i) from test \g /dev/null
\! bash scheduler.sh > after
SQL
pg_ctl -s -w -m fast stop
cat before after
"""
    isolated.execute(root, 512, 90, script, packet)
    before, end, extra = (root/"output").read_bytes().split(b"complete\n")
    e.require(not extra, "probe records")
    result = interval(before+b"complete\n", end+b"complete\n", "worker")
    e.require(result["backend"]["queue_ns"] > 0, "queue movement unconfirmed")
    return result


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from . import slot

    cli = argparse.ArgumentParser(description="Probe guest counters on a disposable worker server.")
    cli.add_argument("root", type=Path)
    cli.add_argument("prior", type=Path)
    cli.add_argument("--run", required=True, type=Path, help="reviewed binary build tar")
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(probe(args.root, args.prior, args.run)))
