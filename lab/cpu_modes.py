"""Reconcile user and kernel CPU ticks with scheduled backend time."""
from . import evidence as e, isolated, scan_groups, scheduler

TICK_NS = 10_000_000  # The snapshot reader requires CLK_TCK = 100.


def totals(groups):
    e.require(len(groups) == 4, "CPU groups")
    values = [g["backend"] for g in groups]
    fields = ("user_ticks", "kernel_ticks", "cpu_ns")
    result = {k: sum(row[k] for row in values) for k in fields}
    for row in [*values, result]:
        residual = (row["user_ticks"]+row["kernel_ticks"])*TICK_NS-row["cpu_ns"]
        e.require(abs(residual) <= 2*TICK_NS, "backend CPU accounting")
    return result


def classify(first, second):
    """Orient the full CPU split by SQL time. Keep near ties unresolved."""
    fast, slow = sorted((first, second), key=lambda m: m["us"])
    delta = {k: slow["cpu"][k]-fast["cpu"][k] for k in ("user_ticks", "kernel_ticks", "cpu_ns")}
    lead = delta["user_ticks"]-delta["kernel_ticks"]
    if delta["cpu_ns"] <= 2*TICK_NS or abs(lead) <= 4:
        return "unresolved"
    return "user" if lead > 0 else "kernel"


def summary(cells):
    result = {}
    for cell in cells:
        key = cell["method"]+"-"+str(cell["width"])
        pairs = cell["stream"]+cell["cold"]
        members = [m for p in pairs for m in p["members"]]
        e.require(len(members) == 12 and key not in result, "CPU matrix")
        counts = dict(user=0, kernel=0, unresolved=0)
        residuals = []
        for m in members:
            for row in [m["cpu"], *(r["backend"] for r in m["groups"])]:
                residuals.append(abs((row["user_ticks"]+row["kernel_ticks"])*TICK_NS-row["cpu_ns"]))
        for pair in pairs:
            a, b = pair["members"]
            if 20*abs(b["us"]-a["us"]) > a["us"]:
                counts[classify(a, b)] += 1
        result[key] = dict(user_ticks=sum(m["cpu"]["user_ticks"] for m in members),
                           kernel_ticks=sum(m["cpu"]["kernel_ticks"] for m in members),
                           failures=counts, max_residual_ns=max(residuals))
    e.require(set(result) == {"sync-8", "sync-128", "worker-8", "worker-128"}, "CPU cells")
    sync = [result[k]["failures"] for k in ("sync-8", "sync-128")]
    return dict(cells=result, sync_user_majority=2*sum(c["user"] for c in sync) >
                sum(sum(c.values()) for c in sync))


def read_probe(raw, method, *, fenced=False, reads=False):
    records = raw.split(b"group ")
    e.require(len(records) == 6 and not records[0], "probe snapshots")
    shots = [b"group "+s for s in records[1:]]
    groups = scan_groups.series(shots, method, [None]*32, modes=True, fenced=fenced, reads=reads)
    total = totals(groups)
    e.require(total["user_ticks"] and total["kernel_ticks"], "CPU mode movement unconfirmed")
    if reads:
        tasks = [t for g in groups for t in (g["backend"], *g["workers"], *g["births"])]
        e.require(all(sum(t[k] for t in tasks) > 0 for k in ("calls", "returned", "voluntary")),
                  "missing read activity")
    return dict(method=method, groups=groups, total=total)


def probe(root, prior, archive, method, *, fenced=False, reads=False):
    e.require(method in ("sync", "worker"), "probe method")
    setup, packet = scheduler.prepare_probe(root, prior, archive)
    if reads:
        e.require(fenced, "fenced read probe required")
        setup += "export SCAN_READS=1\n"
    if fenced:
        setup += "export SCAN_FENCE=1\n"
    script = setup+f"method={method}\n"+r"""
export SCAN_MODES=1
SCAN_HZ=$(getconf CLK_TCK)
test "$SCAN_HZ" = 100
export SCAN_HZ
pg_ctl -s -w -l server.log -o "-c listen_addresses='' -k /tmp -c shared_buffers=16MB -c autovacuum=off -c max_parallel_workers_per_gather=0 -c io_method=$method" start
{
    echo 'create table test as select i from generate_series(1,600000) as i;'
    echo 'SELECT pg_backend_pid() AS scan_pid \gset'
    echo '\setenv SCAN_PID :scan_pid'
    for i in {0..32}; do
        echo 'select sum(i) from test;'
        if ((i%8 == 0)); then echo "\! bash scheduler.sh $i > at$i"; fi
    done
} | psql -X -v ON_ERROR_STOP=1 -Atq postgres > answers
pg_ctl -s -w -m fast stop
test "$(wc -l <answers)" = 33
test "$(sort -u answers)" = 180000300000
cat at0 at8 at16 at24 at32
"""
    isolated.execute(root, 512, 90, script, packet)
    return read_probe((root/"output").read_bytes(), method, fenced=fenced, reads=reads)


if __name__ == "__main__":
    import argparse
    from pathlib import Path
    from . import slot

    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("method", choices=("sync", "worker"))
    cli.add_argument("root", type=Path)
    cli.add_argument("prior", type=Path)
    cli.add_argument("--run", type=Path, required=True, help="reviewed stock and observer packet")
    cli.add_argument("--fenced", action="store_true")
    cli.add_argument("--reads", action="store_true")
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(probe(args.root, args.prior, args.run, args.method, fenced=args.fenced, reads=args.reads)))
