"""Delay-free cold scans. Count switches within read waits, never score CPU."""
import argparse
from pathlib import Path

from . import evidence as e, isolated, pressure, slot, visibility, waits, wait_trace

ORDER = [str(width)+mode for mode in "pnvhd" for width in (24, 128)]
# The independent serial-width recount for every cold 24 and 128 KiB scan.
SEQUENCE = "c38744a8614234b80acf940ffedb2d5bddc9ebe5422a6219d468da5793f948ea"

PIN_ORDER = [f"{mb}-{width}{mode}" for mb in (16, 24) for width in (24, 32, 128) for mode in "pn"]


CONNECTION_ORDER = [f"{limit}-{width}{mode}" for limit in (80, 100, 120)
                    for width in (16, 24, 32, 128) for mode in "pn"]


def script(pins, connections=False):
    if connections:
        order = ["16-"+name for name in CONNECTION_ORDER]
    else:
        order = PIN_ORDER if pins else ["16-"+name for name in ORDER]
    return cold_script(order, 8 if pins or connections else 32)


def cold_script(order, scans, *, prewarm=False):
    schedule = " ".join(order+order[::-1])
    return wait_trace.INIT + f"prewarm={int(prewarm)}\nscans={scans}\nfor entry in {schedule}" + r"""; do
    mb=${entry%%-*}
    index=${entry#*-}
    setting=""
    column=""
    if ((prewarm)); then
        setting="-c max_connections=100"
        column=", current_setting('max_connections')"
    elif [[ "$index" = *-* ]]; then
        setting="-c max_connections=${index%-*}"
        column=", current_setting('max_connections')"
        index=${index#*-}
    fi
    export ANDAR_WAIT=${index: -1}
    width=${index%?}
    server=diagnostic
    if test "$ANDAR_WAIT" = p; then server=postgres; fi
    pg_ctl -s -w -l server.log -p "$PWD/local/bin/$server" -o "-c listen_addresses='' -k /tmp $setting -c shared_buffers=${mb}MB -c autovacuum=off -c max_parallel_workers_per_gather=0 -c effective_io_concurrency=1 -c io_method=worker -c io_combine_limit=${width}kB" start || { tail server.log >&2; exit 1; }
    if test -z "${ready:-}"; then
        psql -X -v ON_ERROR_STOP=1 -Atq postgres <<'SQL'
CREATE EXTENSION pg_buffercache;
CREATE TABLE fixture(id integer, value integer);
INSERT INTO fixture SELECT i,i*7 FROM generate_series(1,1000000) AS i;
VACUUM (FREEZE, ANALYZE) fixture;
CHECKPOINT;
SQL
        if ((prewarm)); then psql -X -v ON_ERROR_STOP=1 -Atq postgres -c 'CREATE EXTENSION pg_prewarm'; fi
        ready=1
    fi
    {
        echo "SELECT json_build_array('$index', current_setting('server_version_num'), current_setting('shared_buffers'), current_setting('effective_io_concurrency'), current_setting('autovacuum'), current_setting('max_parallel_workers_per_gather'), current_setting('io_method'), current_setting('io_combine_limit')$column);"
        echo 'PREPARE probe AS SELECT sum(value) FROM fixture;'
        for ((i=0;i<=scans;i++)); do
            if ((i)); then
                echo "SELECT 1 / (buffers_skipped = 0)::int FROM pg_buffercache_evict_relation('fixture'::regclass) \g /dev/null"
            fi
            echo 'EXPLAIN (ANALYZE, BUFFERS, IO, TIMING OFF, SUMMARY OFF, FORMAT JSON) EXECUTE probe;'
        done
        if ((prewarm && mb >= 64)); then
            echo "SELECT pg_prewarm('fixture');"
            echo 'EXPLAIN (ANALYZE, BUFFERS, TIMING OFF, SUMMARY OFF, FORMAT JSON) EXECUTE probe;'
        fi
        echo 'EXECUTE probe;'
    } | psql -X -v ON_ERROR_STOP=1 -Atq postgres
    pg_ctl -s -w -m fast stop
done
"""


def scan(doc, mode, width, warmup, *, pins=False, large=False):
    e.require(not large or (mode == "p" and pins), "large stock only")
    rows, heap = (2000000, 8850) if large else (1000000, 4425)
    plan = doc[0]["Plan"]
    node, = plan["Plans"]
    pages = node["Shared Read Blocks"]
    e.require(plan["Node Type"] == "Aggregate" and plan["Actual Rows"] == 1
              and node["Node Type"] == "Seq Scan" and node["Relation Name"] == "fixture"
              and node["Actual Rows"] == rows and node["Actual Loops"] == 1
              and pages+node["Shared Hit Blocks"] == heap and "Execution Time" not in doc[0],
              "switch probe plan")
    row = waits.sample(node, pages)
    e.require(warmup or (pages == heap and (pins or row["count"] == 1476)), "different cold scan")
    if mode == "p":
        e.require("Andar IO" not in node and "Andar mode" not in node, "unexpected diagnostic")
        return row
    trace = wait_trace.trace(node, mode, row["count"], pages, width)
    if pins:
        block = peak = 0
        for item in node["Andar IO"].split():
            start, length, _, _ = map(int, item.split(":"))
            e.require(start == block, "non-contiguous range")
            block += length
            peak = max(peak, length)
        e.require(block == pages, "range coverage")
        return dict(**row, sequence=trace["sequence"], ahead=trace["ahead"], largest=peak)
    e.require(warmup or trace["sequence"] == SEQUENCE, "different cold ranges")
    groups = {}
    for item, flag in zip(node["Andar IO"].split(), trace["flags"], strict=True):
        key = "ahead" if int(item.split(":")[2]) else "direct"
        group = groups.setdefault(key, dict(count=0, waits=0, signals=0))
        group["count"] += 1
        group["waits"] += bool(flag & 3)
        group["signals"] += bool(flag & 32)
        if mode in "vd":
            group["switches"] = group.get("switches", 0) + bool(flag & 64)
            group["signaled_switches"] = group.get("signaled_switches", 0) + (flag & 96 == 96)
    return dict(**row, groups=groups)


def replay(raw, *, pins=False, connections=False):
    docs = iter(visibility.documents(raw))
    result = []
    schedule = CONNECTION_ORDER if connections else PIN_ORDER if pins else ORDER
    for order in (schedule, schedule[::-1]):
        members = {}
        for label in order:
            budget, _, name = label.rpartition("-")
            mb = budget if pins else "16"
            extra = [budget] if connections else []
            width, mode = int(name[:-1]), name[-1]
            e.require(next(docs) == [name, "190000", mb+"MB", "1", "off", "0", "worker", f"{width}kB", *extra],
                      "switch probe settings")
            rows = [scan(next(docs), mode, width, i == 0, pins=pins or connections)
                    for i in range(9 if pins or connections else 33)]
            e.require(next(docs) == 3500003500000, "switch probe answer")
            members[label] = rows[1:]
        if pins or connections:
            for label in schedule[::2]:
                for a, b in zip(members[label], members[label[:-1]+"n"], strict=True):
                    e.require((a["count"], a["capacity"]) == (b["count"], b["capacity"]),
                              "pin probe disagreement")
        result.append(members)
    e.require(not list(docs), "extra scans")
    return result


def study(root, calibration, archive=None, *, pins=False, connections=False):
    e.require(not (pins and connections), "ambiguous probe")
    control = wait_trace.calibrate(calibration)
    if archive:
        packet = archive.read_bytes()
        e.require(wait_trace.packet_info(packet) == control["binary"], "uncalibrated switch probe")
        e.require(isolated.prepare(root) == control["build"], "calibration environment")
        pressure.save(root/"request.json", dict(calibration=e.digest(control)))
        isolated.execute(root, 512, 300, script(pins, connections), packet)
    e.require((root/"output").stat().st_size <= 64*1024**2 and
              pressure.read(root/"build.json") == control["build"] and
              pressure.read(root/"request.json") == dict(calibration=e.digest(control)), "switch identity")
    orders = replay((root/"output").read_bytes(), pins=pins, connections=connections)
    return dict(calibration=e.digest(control), orders=orders)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("calibration", type=Path)
    cli.add_argument("--run", type=Path)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--connections", action="store_true", help="vary max_connections at 16 MiB")
    mode.add_argument("--pins", action="store_true", help="compare 16 and 24 MiB pin budgets")
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.calibration, args.run,
                             pins=args.pins, connections=args.connections)))
