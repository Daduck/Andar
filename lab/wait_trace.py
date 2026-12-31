"""Qualify a disposable, single-backend read-wait diagnostic."""
import argparse
import hashlib
import io
from pathlib import Path
import struct
import tarfile

from . import evidence as e, isolated, pressure, slot, visibility, waits


def packet_info(packet):
    with tarfile.open(fileobj=io.BytesIO(packet), mode="r:") as t:
        paths = ("local/bin/postgres", "local/bin/diagnostic")
        for path in (*paths, "builds"):
            e.require(t.getnames().count(path) == 1 and t.getmember(path).isreg(), "diagnostic entry")
        lines = [hashlib.sha256(t.extractfile(path).read()).hexdigest()+"  "+path for path in paths]
        e.require(t.extractfile("builds").read().decode().splitlines() == lines and
                  lines[0][:64] != lines[1][:64], "diagnostic builds")
    return dict(packet=hashlib.sha256(packet).hexdigest(), builds=lines)


def trace(node, mode, count, pages, width):
    e.require(node.get("Andar mode") == ord(mode), "diagnostic mode")
    items = node["Andar IO"].split()
    e.require(len(items) == count, "request loss")
    digest = hashlib.sha256()
    flags = []
    ahead = blocks = 0
    for item in items:
        block, size, lead, mask = map(int, item.split(":"))
        e.require(0 <= block and 1 <= size <= width//8 and 0 <= lead <= node["Prefetch Capacity"]
                  and 0 <= mask < 128, "invalid request")
        e.require((not mask & 4 or mask & 1) and (not mask & 8 or mask & 4)
                  and (not mask & 48 or mask & 8) and (mode in "rsvd" or not mask & 64),
                  "invalid wait path")
        digest.update(struct.pack("<II", block, size))
        blocks += size
        ahead += lead > 0
        flags.append(mask)
    e.require(blocks == pages and sum(bool(f & 3) for f in flags) == node["I/O Waits"],
              "native counter disagreement")
    return dict(sequence=digest.hexdigest(), ahead=ahead, flags=flags)


def controls(raw):
    docs = list(visibility.documents(raw))
    e.require(len(docs) == 4 and docs[1] == docs[3] == 200010000, "control answers")
    rows = []
    for mode, doc in zip("rs", docs[::2]):
        node, = doc[0]["Plan"]["Plans"]
        pages = node["Shared Read Blocks"]
        e.require(node["Node Type"] == "Seq Scan" and node["Relation Name"] == "fixture"
                  and node["Actual Rows"] == 20000 and node["Actual Loops"] == 1
                  and 0 < pages < 200 and node["Shared Hit Blocks"] == 0, "control plan")
        counts = waits.sample(node, pages)
        sample = trace(node, mode, counts["count"], pages, 24)
        flags = sample["flags"]
        passed = sum(f == 0 if mode == "r" else (f & 109) == 109 for f in flags)
        e.require(len(flags) >= 20 and passed*10 >= len(flags)*9, "wait calibration")
        rows.append(dict(mode=mode, passed=passed, **sample))
    e.require(rows[0]["sequence"] == rows[1]["sequence"], "different control ranges")
    return rows


INIT = r"""
tar xf -
sha256sum --check builds >&2
export PATH="$PWD/local/bin:$PATH" LD_LIBRARY_PATH="$PWD/local/lib" PGDATA="$PWD/db" PGHOST=/tmp
initdb --auth=trust --no-sync >/dev/null
export SCAN_SERVER=diagnostic SCAN_HZ=100 SCAN_FENCE=1 SCAN_MODES=1 SCAN_READS=1
test "$(getconf CLK_TCK)" = "$SCAN_HZ"
"""

SCRIPT = INIT + r"""
for mode in r s; do
    export ANDAR_WAIT=$mode
    if test "$mode" = s; then export ANDAR_SLOW_WORKER=1; fi
    pg_ctl -s -w -l server.log -p "$PWD/local/bin/diagnostic" -o "-c listen_addresses='' -k /tmp -c shared_buffers=16MB -c autovacuum=off -c max_parallel_workers_per_gather=0 -c effective_io_concurrency=1 -c io_method=worker -c io_combine_limit=24kB" start
    if test "$mode" = r; then
        psql -X -v ON_ERROR_STOP=1 -Atq postgres <<'SQL'
CREATE EXTENSION pg_buffercache;
CREATE TABLE fixture AS SELECT i FROM generate_series(1,20000) AS i;
VACUUM (FREEZE, ANALYZE) fixture;
CHECKPOINT;
SQL
    fi
    psql -X -v ON_ERROR_STOP=1 -Atq postgres <<'SQL'
SELECT 1 / (buffers_skipped = 0)::int FROM pg_buffercache_evict_relation('fixture'::regclass) \g /dev/null
EXPLAIN (ANALYZE, BUFFERS, IO, TIMING OFF, SUMMARY OFF, FORMAT JSON) SELECT sum(i) FROM fixture;
SELECT sum(i) FROM fixture;
SELECT pg_backend_pid() AS scan_pid \gset
\setenv SCAN_PID :scan_pid
\! bash scheduler.sh 0 > census
SQL
    grep -q '^boundary 0 100 ' census
    test "$(grep -c '^worker ' census)" -ge 2
    test "$(grep -c '^backend ' census)" = 1
    pg_ctl -s -w -m fast stop
done
"""


def calibrate(root, archive=None):
    if archive:
        packet = archive.read_bytes()
        info = packet_info(packet)
        isolated.prepare(root)
        pressure.save(root/"request.json", info)
        census = (e.ROOT/"bench/observer/scheduler.sh").read_text()
        isolated.execute(root, 512, 120, "cat >scheduler.sh <<'END'\n"+census+"\nEND\n"+SCRIPT, packet)
    return dict(build=pressure.read(root/"build.json"), binary=pressure.read(root/"request.json"),
                controls=controls((root/"output").read_bytes()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--run", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(calibrate(args.root, args.run)))
