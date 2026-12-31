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


def count(raw, counter, limit, *, overlap=None, mapped=False):
    """Read the fixed record offsets directly. Exclude planning, warmup and answer."""
    cursor = 0
    counts = []
    tickets = set()
    pending = {}
    markers = iter(["prepare", *[f"pass{i}" for i in range(33)], "answer"])
    step = None
    if mapped:
        require(0 < counter <= 524288 and len(raw) == 64*counter, "mapping length")
    while cursor < len(raw):
        if mapped:
            require(struct.unpack_from("<I", raw, cursor+60)[0] == cursor//64+1, "slot")
        if mapped and raw.startswith(b"M2\0\0", cursor):
            step = raw[cursor+4:cursor+60].rstrip(b"\0").decode("ascii")
            tickets.add(cursor//64+1)
            end = cursor+63
        elif not mapped and raw.startswith(b"STEP ", cursor):
            end = raw.index(b"\n", cursor)
            step = raw[cursor+5:end].decode("ascii")
        else:
            end = None
        if end is not None:
            require(not pending and step == next(markers, None), "step order")
            if step.startswith("pass") and step != "pass0":
                counts.append([0]*limit)
                if overlap is not None:
                    overlap.append(dict(starts=0, overlapping=0, peak=0, sequence=hashlib.sha256()))
            cursor = end + 1
            continue
        tag = raw[cursor:cursor+4]
        length, status, done, size, ticket = struct.unpack_from("<5I", raw, cursor+44)
        version = b"A2" if mapped else b"A1"
        require(step and tag in (version+b"BA", version+b"EA"), "not a scan record")
        require(0 < ticket <= counter and ticket not in tickets, "ticket")
        tickets.add(ticket)
        identity = raw[cursor+4:cursor+20]
        target = raw[cursor+24:cursor+48]
        if tag.endswith(b"BA"):
            require(identity not in pending and not (status or done or size), "begin")
            pending[identity] = target
            if overlap is not None and step.startswith("pass") and step != "pass0":
                row = overlap[-1]
                row["starts"] += 1
                row["overlapping"] += len(pending) > 1
                row["peak"] = max(row["peak"], len(pending))
                row["sequence"].update(raw[cursor+40:cursor+48])
        else:
            require(pending.pop(identity, None) == target, "unpaired completion")
            require(status == 1 and 1 <= done == length <= limit and size == done*8192, "completion")
            if step.startswith("pass") and step != "pass0":
                counts[-1][done-1] += 1
        cursor += 64
    require(not pending and len(tickets) == counter and step == "answer" and len(counts) == 32,
            "incomplete scan")
    if overlap is not None:
        for sample in overlap:
            sample["sequence"] = sample["sequence"].hexdigest()
    return counts


def check(root, report, *, overlap=False):
    cells = report["cells"]
    expected = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    study = json.loads((root/"request.json").read_bytes())["stage"]
    require(study in ("widths", "million", "mapped", "read-widths", "serial-widths"), "unknown study")
    if study in ("read-widths", "serial-widths"):
        expected = [("worker", n) for n in (8, 16, 24, 128)]
    require([(r["method"], r["width"]) for r in cells] == expected, "cells")
    sizes, heap = ([16], 4425) if study != "widths" else ([2, 4, 8, 16], 1770)
    rejected = set()
    traces = {}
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
                    if study == "serial-widths":
                        require(archive.extractfile(label+".settings").read() ==
                                f"190000|16MB|1|off|0|worker|{width}kB\n".encode(), "concurrency")
                    raw = archive.extractfile(label+".events").read()
                    counter, = struct.unpack("<I", archive.extractfile(label+".count").read())
                    samples = [] if overlap else None
                    rows = count(raw, counter, width//8, overlap=samples, mapped=study == "mapped")
                    if overlap:
                        traces[f"{method}-{width}-{mb}-{profile}"] = samples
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
    result = dict(passes=passes, operations=operations, pages=pages, eligible_mib=eligible)
    if overlap:
        result["overlap"] = traces
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("report", type=Path)
    cli.add_argument("--overlap", action="store_true", help="count starts with an earlier open request")
    args = cli.parse_args()
    result = check(args.root, json.loads(args.report.read_bytes()), overlap=args.overlap)
    print(json.dumps(result, sort_keys=True))
