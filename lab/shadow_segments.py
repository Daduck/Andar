"""Exercise 7d request identity on closed 7b binary journals, without a running server."""
import argparse
from collections import Counter
import io
from pathlib import Path
import struct
import subprocess
import tempfile

from . import evidence as e, frozen, observer, observer_events as ev, slot

BINARY = frozen.BINARY.with_name("segment_shadow"+frozen.BINARY.suffix)
ADDRESS = struct.Struct("<5I")
REQUEST = struct.Struct("<QQQ6I")
REPLY = struct.Struct("<IQQQII")


def compare(raw, expected, publication):
    stream = io.BytesIO(raw)
    for i, (status, primary) in enumerate(expected, 1):
        header = stream.read(REPLY.size)
        e.require(len(header) == REPLY.size and REPLY.unpack(header) == (i, *publication, status, len(primary)),
                  "missing or unmatched reply")
        e.require(stream.read(len(primary)) == primary, "partial or different page bytes")
    e.require(not stream.read(1), "extra reply")


def audit(path, method, width):
    original = observer.evaluate(path, method, width, smoke=True, binary=True)
    data = observer.files(path)
    ev.decode_cell(data)
    with tempfile.TemporaryDirectory() as tmp:
        source = Path(tmp)/"output"
        source.write_bytes(data.pop("export.tar"))
        meta, raw, _ = frozen.inspect(frozen.unpack(source), method)
        catalog = meta["manifest"]
        cluster, generation = int(catalog["cluster"]), meta["generation"]
        e.require(generation == original["generation"], "changed export")
        positions, mapping = {}, {}
        for name, location in catalog["mapping"].items():
            _, database, relation = location.split("/")
            key = (1663, int(database), int(relation), 0)
            offset = catalog["offsets"][name+".bin"]
            pages = meta["heap" if name == "fixture" else "index"]
            mapping[key] = (offset, pages)
            for block in range(pages):
                positions[(*key, block)] = offset+block

        payload = bytearray(struct.pack("<4sQQI", b"ADS2", cluster, generation, len(positions)))
        for key in sorted(positions):
            payload.extend(ADDRESS.pack(*key))
        for key in sorted(positions):
            start = positions[key]*frozen.PAGE
            payload.extend(raw[start:start+frozen.PAGE])

        requests, expected = [], []
        first = min(positions)
        publication = cluster, generation, 3
        requests.append(REQUEST.pack(cluster, generation, 1, *first, 1))
        expected.append((1, b""))
        for cid, gen, key, count, status in (
            (cluster ^ 1, generation, first, 1, 1),
            (cluster, generation ^ 1, first, 1, 1),
            (cluster, generation, (*first[:3], 1, 0), 1, 2),
            (cluster, generation, max(positions), 2, 2),
            (cluster, generation, first, 17, 2),
        ):
            requests.append(REQUEST.pack(cid, gen, 3, *key, count))
            expected.append((status, b""))
        counts = Counter(controls=len(expected), changed=0, unmatched=0, fallbacks=0,
                         mismatches=0, ineligible=0, reader_errors=0, retry_pages=0,
                         shared_hits=sum(original[q]["hits"] for q in ("point", "scan")))
        for name in sorted(data):
            if not name.endswith(".events") or name == "setup.events":
                continue
            for group in ev.parse(data[name], mapping, width//8).values():
                pending = set()
                for row, _, injected in group:
                    counts["requests"] += 1
                    if row.kind == "P":
                        counts["advice"] += 1
                        continue
                    if row.status == 4:
                        counts["failed_io"] += 1
                        continue
                    target = row.target()[:4]
                    base, size = mapping[target]
                    e.require(0 < row.done <= row.length and row.start+row.done <= size, "range")
                    start = (base+row.start)*frozen.PAGE
                    requests.append(REQUEST.pack(*publication, *target, row.start, row.done))
                    expected.append((0, raw[start:start+row.done*frozen.PAGE]))
                    counts["compared"] += 1
                    counts["pages"] += row.done
                    counts["cancellations"] += int(injected and name == "cancel.events")
                    returned = {(*target, row.start+i) for i in range(row.done)}
                    retry = pending & returned
                    counts["retry_pages"] += len(retry)
                    counts["retry_ranges"] += bool(retry)
                    pending -= retry
                    if row.status == 2:
                        counts["partial"] += 1
                        pending.update((*target, row.start+i) for i in range(row.done, row.length))
                e.require(not pending, "unresolved partial range")
        e.require(counts["requests"] == original["pairs"] ==
                  counts["advice"]+counts["failed_io"]+counts["compared"]
                  and counts["pages"] == original["replayed"], "incomplete coverage")
        payload.extend(struct.pack("<I", len(requests)))
        output = subprocess.check_output([BINARY], input=payload+b"".join(requests), cwd=tmp, timeout=60)
        compare(output, expected, publication)
        return dict(method=method, width=width, generation=generation, **counts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        results = [audit(args.root/f"{m}-{w}", m, w) for m, w in observer.CELLS]
        e.require(len({r["generation"] for r in results}) == 4, "duplicate version")
        print(e.encode(dict(offline=True, cells=results)))
