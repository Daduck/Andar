"""Size a hypothetical full copy from an already verified forwarding report."""
import argparse
import json
from pathlib import Path

from .check_stock import require


def volume(cell, profile):
    """Count timed heap completions only. A shared hit supplies no copy."""
    reads = hits = first = ranges = largest = 0
    pairs = cell[profile]["pairs"]
    require(len(pairs) == 6 and all(len(p) == 2 for p in pairs), "pair count")
    for i, pair in enumerate(pairs):
        for side, row in enumerate(pair):
            expected = i > 0 and i % 2 == side
            require(row["mapped"] is expected and ("relay" in row) == expected, "assignment")
            if not expected:
                continue
            counts = row["profile"]
            require(row["relay"]["live_scans"] == len(counts) == 32, "scan count")
            require(all(type(n) is int and 0 <= n <= 4425 for n in counts)
                    and sum(counts) == row["reads"] == 4425*32-row["hits"], "page count")
            for n, bins in zip(counts, row["histograms"], strict=True):
                require(len(bins) == cell["width"]//8
                        and all(type(v) is int and v >= 0 for v in bins)
                        and sum(j*v for j, v in enumerate(bins, 1)) == n, "completion widths")
                ranges += sum(bins)
                for j, v in enumerate(bins, 1):
                    if v:
                        largest = max(largest, j)
            first += sum(counts[:8])
            reads += row["reads"]
            hits += row["hits"]
    return dict(method=cell["method"], width=cell["width"], profile=profile, scans=160,
                reads=reads, hits=hits, ranges=ranges, max_pages=largest,
                first_eight=first, later=reads-first, copy_bytes=reads*8192)


def describe(report):
    expected = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    require([(c["method"], c["width"]) for c in report["cells"]] == expected, "matrix")
    return [volume(cell, k) for cell in report["cells"] for k in ("stream", "cold")]


def batches(trace, relay, row, *, widths=None):
    """Count only timed pages completed inside each transmitted batch."""
    from lab import forward, observer_events as ev
    require(forward.audit(relay, trace) == row["relay"], "changed relay")
    edges = [b"prepare", *(f"pass{i}".encode() for i in range(33)), b"answer"]
    step = -1
    counts = [[0]*len(hist) for hist in row["histograms"]]
    begin = 0
    for line in relay.splitlines():
        if not line.startswith(b"batch "):
            continue
        end = int(line.split()[2])
        pages = 0
        for slot in range(begin, end):
            offset = slot*64
            tag, phase, kind, *fields, ticket = ev.RECORD.unpack_from(trace, offset)
            require(ticket == slot+1 and tag in (b"M2", b"A2"), "slot identity")
            if tag == b"M2":
                step += 1
                require(step < len(edges) and trace[offset+4:offset+60].rstrip(b"\0") == edges[step],
                        "step order")
            elif 2 <= step < 34 and phase == b"E" and kind != b"P":
                status, done, size = fields[-3:]
                bins = counts[step-2]
                require(kind in (b"S", b"A") and status in (1, 2)
                        and 0 < done <= len(bins) and size == done*8192, "completed prefix")
                bins[done-1] += 1
                pages += done
                if widths is not None:
                    widths.append(done)
        yield pages
        begin = end
    require(step == 34 and counts == row["histograms"], "different timed completions")


def retention(report, root, *, members=None):
    from lab import evidence, observer, range_cost
    result = describe(report)
    for i, (cell, attempts) in enumerate(zip(report["cells"], report["attempts"], strict=True)):
        name = f'{cell["method"]}-{cell["width"]}'
        trial = root/name/str(len(attempts))/"runs"/"trial"
        source = json.loads((trial/"pending.json").read_bytes())
        require(evidence.digest(source) == report["reports"][i] and source["cells"] == [cell],
                "different unit")
        files = observer.files(trial/name)
        for j, profile in enumerate(("stream", "cold")):
            summary = result[2*i+j]
            sizes = []
            for n in range(1, 6):
                key = f"{profile}-{n}-{n%2}"
                trace = range_cost.expand(files[key+".events.gz"])
                row = cell[profile]["pairs"][n][n%2]
                widths = bytearray() if members is not None else None
                sizes.extend(batches(trace, files[key+".relay"], row, widths=widths))
                if members is not None:
                    members.append(bytes(widths))
            transport = report["transport"][2*i+j]
            require(sum(sizes) == summary["reads"] and len(sizes) == transport["batches"],
                    "batch totals")
            summary.update(batches=len(sizes), peak=max(sizes), above_32=sum(v > 32 for v in sizes))
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("report", type=Path)
    cli.add_argument("--matrix", type=Path, help="recount pages held until each batch acknowledgement")
    args = cli.parse_args()
    report = json.loads(args.report.read_bytes())
    print(json.dumps(retention(report, args.matrix) if args.matrix else describe(report), sort_keys=True))
