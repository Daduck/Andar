"""Independently recount the split stock/A2 journals without lab imports."""
import argparse
import gzip
import json
from pathlib import Path
import tarfile

from .check_stock import journal, masks, recount, require, scans
from .check_widths import count


def assess(samples):
    require(len(samples) == 6 and all(len(pair) == 2 for pair in samples), "design")
    left, right = samples[0]
    noise = 100*abs(right[0]-left[0])/left[0]
    changes = []
    for i, pair in enumerate(samples[1:]):
        a, b = pair if i % 2 == 0 else reversed(pair)
        changes.append(100*(a[0]-b[0])/a[0])
    band = sorted(changes)[1:4]
    matched = all(a[1:] == b[1:] for a, b in samples)
    verdict = "within budget"
    if band[1] < -5 or band[0] < -10:
        verdict = "diagnostic only"
    if not matched or noise > 5:
        verdict = "inconclusive"
    return dict(noise=noise, matched=matched, changes=changes, band=band, samples=samples, verdict=verdict)


def member(archive, name, method, width, mapped, target, row):
    def read(ext):
        return archive.extractfile(name+ext).read()

    times, reads = scans(read(".sql"))
    require(reads == target == row["profile"] and row["mapped"] is mapped and row["exposed"]
            and min(reads) >= (4425 if name.startswith("cold") else 3319), "work")
    require(read(".settings") == f"190000|16MB|16|off|0|{method}|{width}kB\n".encode(), "settings")
    shots = [masks(read(f".at{i}"), "split") for i in range(0, 33, 8)]
    groups, cpu = recount(shots, method, times, modes=True, fenced=True, reads=True)
    require(groups == row["groups"] and cpu == row["cpu"], "scheduling")
    if mapped:
        with gzip.GzipFile(fileobj=archive.extractfile(name+".events.gz")) as stream:
            raw = stream.read((32 << 20)+1)
        slots = int.from_bytes(read(".count"), "little")
        require(slots == 2*row["operations"]+35, "markers and operations")
        bins = count(raw, slots, width//8, mapped=True)
        require(bins == row["histograms"] and not row["width_failures"], "histograms")
        for hist, pages in zip(bins, reads, strict=True):
            require(sum(n*w for w, n in enumerate(hist, 1)) == pages
                    and (width == 8 or 2*hist[0] <= pages), "wide coverage")
    else:
        expected = ["STEP prepare", *[f"STEP pass{i}" for i in range(33)], "STEP answer"]
        require(read(".events").decode().splitlines() == expected and row["operations"] == 0, "stock")
    sample = [sum(times), sum(reads), 32*4425-sum(reads)]
    require(sample == [row["us"], row["reads"], row["hits"]], "accounting")
    return sample


def check(root, report, reference, host):
    nonce = json.loads((root/"request.json").read_bytes())["nonce"]
    lines = []
    summary = []
    order = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    for (method, width), cell, ref in zip(order, report["cells"], reference["cells"], strict=True):
        require(all((r["method"], r["width"]) == (method, width) for r in (cell, ref)), "order")
        with tarfile.open(journal(root/f"{method}-{width}"), "r:") as archive:
            require(len(set(archive.getnames())) == len(archive.getnames()), "duplicate")
            records = iter(archive.extractfile("activity").read().decode().splitlines())
            for profile in ("stream", "cold"):
                target = ref["buffers"]["16"][profile]["profile"]
                samples = []
                for i, pair in zip(range(6), cell[profile]["pairs"], strict=True):
                    samples.append([])
                    for j, row in zip(range(2), pair, strict=True):
                        name = f"{profile}-{i}-{j}"
                        for edge in ("open", "begin", "end"):
                            line = next(records)
                            key, state, n, gap, elapsed, cpu = line.split()
                            require(key == f"{nonce}:{method}-{width}-{name}:{edge}" and state == "clear"
                                    and int(n) > 0 and 0 <= int(gap) <= min(500, int(elapsed))
                                    and int(elapsed) <= int(n)*int(gap) and 0 <= int(cpu) <= 100, "host")
                            lines.append(line)
                        observed = (i, j) in {(1, 1), (2, 0), (3, 1), (4, 0), (5, 1)}
                        samples[-1].append(member(archive, name, method, width, observed, target, row))
                result = assess(samples)
                require(result == cell[profile]["cost"], "cost")
                summary.append(dict(method=method, width=width, profile=profile, **result))
            require(next(records, None) is None, "extra receipt")
    require(lines == host.read_text().splitlines() and len(lines) == 288, "transcript")
    passed = all(row["verdict"] == "within budget" for row in summary)
    require(passed is report["passed"], "decision")
    return dict(passed=passed, scans=32*len(lines)//3, receipts=len(lines), summary=summary)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "report", "reference", "host"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.root, json.loads(args.report.read_bytes()),
                           json.loads(args.reference.read_bytes()), args.host), sort_keys=True))
