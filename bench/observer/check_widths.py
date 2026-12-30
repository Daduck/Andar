"""Recount synthetic 7b.2 scan widths without the observer decoder or Rust reader."""
import argparse
import hashlib
import json
from pathlib import Path
import struct
import tarfile


def require(condition, message):
    if not condition:
        raise ValueError(message)


def count(raw, counter, limit):
    """Read the fixed A1 byte offsets directly. Exclude planning, warmup and answer."""
    cursor = 0
    counts = []
    tickets = set()
    pending = {}
    markers = iter(["prepare", *[f"pass{i}" for i in range(33)], "answer"])
    step = None
    while cursor < len(raw):
        if raw.startswith(b"STEP ", cursor):
            end = raw.index(b"\n", cursor)
            step = raw[cursor+5:end].decode("ascii")
            require(not pending and step == next(markers, None), "step order")
            if step.startswith("pass") and step != "pass0":
                counts.append([0]*limit)
            cursor = end + 1
            continue
        tag = raw[cursor:cursor+4]
        length, status, done, size, ticket = struct.unpack_from("<5I", raw, cursor+44)
        require(step and tag in (b"A1BA", b"A1EA"), "not a scan record")
        require(0 < ticket <= counter and ticket not in tickets, "ticket")
        tickets.add(ticket)
        identity = raw[cursor+4:cursor+20]
        target = raw[cursor+24:cursor+48]
        if tag == b"A1BA":
            require(identity not in pending and not (status or done or size), "begin")
            pending[identity] = target
        else:
            require(pending.pop(identity, None) == target, "unpaired completion")
            require(status == 1 and 1 <= done == length <= limit and size == done*8192, "completion")
            if step.startswith("pass") and step != "pass0":
                counts[-1][done-1] += 1
        cursor += 64
    require(not pending and len(tickets) == counter and step == "answer" and len(counts) == 32,
            "incomplete scan")
    return counts


def check(root, report):
    cells = report["cells"]
    expected = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    study = json.loads((root/"request.json").read_bytes())["stage"]
    require(study in ("widths", "million", "read-widths"), "unknown study")
    if study == "read-widths":
        expected = [("worker", n) for n in (8, 16, 24, 128)]
    require([(r["method"], r["width"]) for r in cells] == expected, "cells")
    sizes, heap = ([16], 4425) if study != "widths" else ([2, 4, 8, 16], 1770)
    rejected = set()
    pages = operations = passes = 0
    for cell in cells:
        method, width = cell["method"], cell["width"]
        folder = root/f"{method}-{width}"
        path = folder/"output"
        receipt = json.loads((folder/"receipt.json").read_bytes())
        require(hashlib.sha256(path.read_bytes()).hexdigest() == receipt["sha256"], "journal")
        with tarfile.open(path, "r:") as archive:
            require(archive.extractfile("stage").read() == (study+"\n").encode(), "stage")
            for mb in sizes:
                for profile in ("stream", "cold"):
                    label = f"{profile}-{mb}-0"
                    raw = archive.extractfile(label+".events").read()
                    counter, = struct.unpack("<I", archive.extractfile(label+".count").read())
                    rows = count(raw, counter, width//8)
                    reference = cell["buffers"][str(mb)][profile]
                    require(rows == reference["histograms"], "request histogram")
                    for row, reads in zip(rows, reference["profile"], strict=True):
                        total = sum(i*n for i, n in enumerate(row, 1))
                        require(total == reads and 0 <= total <= heap, "page total")
                        if total < (heap if profile == "cold" else heap*0.75):
                            rejected.add(mb)
                        if width > 8 and total-row[0] < total/2:
                            rejected.add(mb)
                        pages += total
                        operations += sum(row)
                        passes += 1
    eligible = sorted(set(sizes)-rejected)
    require(eligible == report["eligible_mib"], "decision")
    return dict(passes=passes, operations=operations, pages=pages, eligible_mib=eligible)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("report", type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.root, json.loads(args.report.read_bytes())), sort_keys=True))
