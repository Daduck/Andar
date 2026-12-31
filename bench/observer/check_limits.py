"""Recount untimed PostgreSQL limit pairs from raw snapshots, plans and receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

from .check_stock import counters, journal, recount, require, scans


def endpoints(raw, groups, backend, *, reads=False):
    # Workers present at warmup contribute their change. A later arrival
    # contributes its last lifetime reading. Do not sum intermediate readings.
    _, (first, last) = counters([s.partition(b"complete\n")[0]+b"complete\n"
                                 for s in (raw[0], raw[-1])], modes=True, reads=reads)
    current = {k: v for k, v in last.items() if k[0] == "worker"}
    result = dict(worker_count=len(current), births=len(last)-len(first),
                  throttles=sum(r["throttles"] for r in groups))
    fields = [("cpu_ns", 0), ("user_ticks", 3), ("kernel_ticks", 4)]
    if reads:
        fields.extend([("calls", 5), ("returned", 6), ("voluntary", 7), ("involuntary", 8)])
    pid, = [k for k in first if k[0] == "backend"]
    for label, index in fields:
        result["backend_"+label] = last[pid][index]-first[pid][index]
        if label in backend:
            require(result["backend_"+label] == backend[label], "backend endpoint")
        result["worker_"+label] = sum(v[index]-(first[k][index] if k in first else 0)
                                      for k, v in current.items())
    return result


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def check(root, report, reference, probe, host):
    meta = json.loads((root/"request.json").read_bytes())
    waits = meta["stage"] == "wait-check"
    serial = waits or meta["stage"] == "serial-check"
    reads = serial or meta["stage"] == "read-check"
    require((reads or meta["stage"] == "limit-check") and meta["build"] ==
            json.loads((root/"build.json").read_bytes()), "request")
    require(reference["eligible_mib"] == [16] and digest(reference) == meta["width_report"], "width")
    raw = (probe/"output").read_bytes().split(b"group ")
    require(len(raw) == 6 and not raw[0], "probe")
    segments, total = recount([b"group "+s for s in raw[1:]], "worker", [], modes=True, fenced=True, reads=reads)
    require(digest(dict(method="worker", groups=segments, total=total)) == meta["probe"] and
            total["kernel_ticks"] and total["user_ticks"], "probe identity")
    refs = {c["width"]: c["buffers"]["16"] for c in reference["cells"] if c["method"] == "worker"}
    if reads:
        require(set(refs) == {8, 16, 24, 128}, "read widths")
        for profile in ("stream", "cold"):
            hist = [refs[w][profile]["histograms"] for w in sorted(refs)]
            require(all(refs[w][profile]["profile"] == refs[8][profile]["profile"] for w in refs),
                    "reference pages")
            a, b, c, d = [sum(sum(row) for row in entries) for entries in hist]
            require(a > b > c == d and [row[:3] for row in hist[3]] == hist[2], "mix")
    require(len(set(meta["nonces"])) == 4 and len({c["generation"] for c in report["cells"]}) == 4,
            "unique cells")
    transcript = []
    bins = {}
    starts = 0
    for index, (cell, nonce, initial) in enumerate(zip(report["cells"], meta["nonces"],
                                                      (8, 128, 8, 128), strict=True)):
        require(cell["width"] == initial and cell["method"] == "worker", "schedule")
        with tarfile.open(journal(root/f"cell-{index}"), "r:") as archive:
            def read(name):
                return archive.extractfile(name).read()

            require(len(archive.getnames()) == len(set(archive.getnames())) and
                    read("stage") == (meta["stage"]+"\n").encode() and
                    read("cell") == f"worker {initial} 1\n".encode(), "stage")
            records = read("activity")
            transcript.append(records)
            lines = records.decode("ascii").splitlines()
            require(len(lines) == 36, "receipt count")
            for profile in ("stream", "cold"):
                for i, pair in zip(range(3), cell[profile], strict=True):
                    first = 8 if index % 2 == i % 2 else 128
                    order = (first, 136-first)
                    if reads:
                        order = ([(8, 16), (16, 24), (24, 128)] if index in (0, 2)
                                 else [(128, 24), (24, 16), (16, 8)])[i]
                    results = {}
                    for side, (size, member) in enumerate(zip(order, pair, strict=True)):
                        label = f"{profile}-{i}-{side}"
                        for edge in ("open", "begin", "end"):
                            key, state, count, gap, elapsed, cpu = lines.pop(0).split(" ")
                            require(key == f"{nonce}:worker-{size}-{label}:{edge}" and state == "clear"
                                    and 0 <= int(gap) <= 500 and int(count) >= 1
                                    and int(gap) <= int(elapsed) <= int(gap)*int(count)
                                    and 0 <= int(cpu) <= 100, "admission")
                        require(member["width"] == size and read(label+".settings") ==
                                f"190000|16MB|{1 if serial else 16}|off|0|worker|{size}kB\n".encode(), "settings")
                        samples = [] if waits else None
                        times, pages = scans(read(label+".sql"), timed=False, io=samples)
                        if waits:
                            hist = refs[size][profile]["histograms"]
                            require(samples[1:] == member["io"] and
                                    [s["count"] for s in samples[1:]] == list(map(sum, hist)),
                                    "I/O samples")
                        require(pages == member["profile"] == refs[size][profile]["profile"] and
                                min(pages) >= (4425 if profile == "cold" else 3319) and
                                member["reads"] == sum(pages) and member["exposed"], "page counts")
                        shots = [read(f"{label}.at{n}") for n in range(0, 33, 8)]
                        groups, backend = recount(shots, "worker", times, modes=True,
                                                  fenced=True, reads=reads)
                        require(groups == member["groups"] and backend == member["cpu"], "samples")
                        results[size] = endpoints(shots, groups, backend, reads=reads)
                        starts += results[size]["births"]
                    require(pair[0]["profile"] == pair[1]["profile"], "pair mismatch")
                    if reads:
                        x, y = sorted(order)
                        low, high = results[x], results[y]
                        joint = True
                        for metric in ("calls", "voluntary", "cpu_ns"):
                            a = low["backend_"+metric]+low["worker_"+metric]
                            b = high["backend_"+metric]+high["worker_"+metric]
                            if not a or 20*(a-b) < a:
                                joint = False
                        bins.setdefault(f"{profile}-{x}-{y}", []).append(
                            dict(first=order[0], low=low, high=high, joint=joint))
                        continue
                    low, high = results[8], results[128]
                    b = high["backend_kernel_ticks"]-low["backend_kernel_ticks"]
                    w = high["worker_kernel_ticks"]-low["worker_kernel_ticks"]
                    joint = b <= -3 and w >= 1+low["worker_count"]+high["worker_count"]
                    bins.setdefault(f"{profile}-{first}", []).append(
                        dict(low=low, high=high, first=first, backend=b, worker=w, joint=joint))
    require(b"".join(transcript) == host.read_bytes().replace(b"\r\n", b"\n"), "host log")
    if reads:
        require(len(bins) == 6 and all(len(v) == 4 for v in bins.values()), "pair count")
        joint = {k: sum(p["joint"] for p in v) for k, v in bins.items()}
        supported = all(joint[f"{profile}-8-16"] >= 3 and joint[f"{profile}-16-24"] >= 3 and
                        joint[f"{profile}-24-128"] <= 1 for profile in ("cold", "stream"))
        expected = dict(pairs=bins, joint=joint, supported=supported)
        require(report["summary"] == expected, "decision")
        return dict(scans=1536, boundaries=240, receipts=144, births=starts, summary=expected)
    orders = {}
    for key, pairs in bins.items():
        require(len(pairs) == 6, "order size")
        row = dict(pairs=pairs, joint=sum(p["joint"] for p in pairs))
        for field in ("backend", "worker"):
            values = sorted(p[field] for p in pairs)
            row[field] = (values[2]+values[3])/2
        orders[key] = row
    expected = dict(orders=orders, shift=min(v["joint"] for v in orders.values()) > 3)
    require(report["summary"] == expected, "decision")
    return dict(scans=1536, boundaries=240, receipts=144, births=starts, summary=expected)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "report", "reference", "probe", "host"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.root, json.loads(args.report.read_bytes()),
                           json.loads(args.reference.read_bytes()), args.probe, args.host),
                     sort_keys=True))
