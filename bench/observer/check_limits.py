"""Recount untimed PostgreSQL limit pairs from raw snapshots, plans and receipts."""
import argparse
import hashlib
import json
from pathlib import Path
import tarfile

from .check_stock import counters, journal, recount, require, scans


def endpoints(raw, groups, backend):
    # Workers present at warmup contribute their change. A later arrival
    # contributes its last lifetime reading. Do not sum intermediate readings.
    _, (first, last) = counters([s.partition(b"complete\n")[0]+b"complete\n"
                                 for s in (raw[0], raw[-1])], modes=True)
    current = {k: v for k, v in last.items() if k[0] == "worker"}
    result = dict(worker_count=len(current), births=len(last)-len(first),
                  throttles=sum(r["throttles"] for r in groups))
    for label, index in (("cpu_ns", 0), ("user_ticks", 3), ("kernel_ticks", 4)):
        result["backend_"+label] = backend[label]
        result["worker_"+label] = sum(v[index]-(first[k][index] if k in first else 0)
                                      for k, v in current.items())
    return result


def digest(obj):
    return hashlib.sha256(json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()).hexdigest()


def check(root, report, reference, probe, host):
    meta = json.loads((root/"request.json").read_bytes())
    require(meta["stage"] == "limit-check" and meta["build"] ==
            json.loads((root/"build.json").read_bytes()), "request")
    require(reference["eligible_mib"] == [16] and digest(reference) == meta["width_report"], "width")
    raw = (probe/"output").read_bytes().split(b"group ")
    require(len(raw) == 6 and not raw[0], "probe")
    segments, total = recount([b"group "+s for s in raw[1:]], "worker", [], modes=True, fenced=True)
    require(digest(dict(method="worker", groups=segments, total=total)) == meta["probe"] and
            total["kernel_ticks"] and total["user_ticks"], "probe identity")
    refs = {c["width"]: c["buffers"]["16"] for c in reference["cells"] if c["method"] == "worker"}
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
                    read("stage") == b"limit-check\n" and
                    read("cell") == f"worker {initial} 1\n".encode(), "stage")
            records = read("activity")
            transcript.append(records)
            lines = records.decode("ascii").splitlines()
            require(len(lines) == 36, "receipt count")
            for profile in ("stream", "cold"):
                for i, pair in zip(range(3), cell[profile], strict=True):
                    first = 8 if index % 2 == i % 2 else 128
                    order = (first, 136-first)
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
                                f"190000|16MB|16|off|0|worker|{size}kB\n".encode(), "settings")
                        times, pages = scans(read(label+".sql"), timed=False)
                        require(pages == member["profile"] == refs[size][profile]["profile"] and
                                min(pages) >= (4425 if profile == "cold" else 3319) and
                                member["reads"] == sum(pages) and member["exposed"], "page counts")
                        shots = [read(f"{label}.at{n}") for n in range(0, 33, 8)]
                        groups, backend = recount(shots, "worker", times, modes=True, fenced=True)
                        require(groups == member["groups"] and backend == member["cpu"], "samples")
                        results[size] = endpoints(shots, groups, backend)
                        starts += results[size]["births"]
                    require(pair[0]["profile"] == pair[1]["profile"], "pair mismatch")
                    low, high = results[8], results[128]
                    b = high["backend_kernel_ticks"]-low["backend_kernel_ticks"]
                    w = high["worker_kernel_ticks"]-low["worker_kernel_ticks"]
                    joint = b <= -3 and w >= 1+low["worker_count"]+high["worker_count"]
                    bins.setdefault(f"{profile}-{first}", []).append(
                        dict(low=low, high=high, first=first, backend=b, worker=w, joint=joint))
    require(b"".join(transcript) == host.read_bytes().replace(b"\r\n", b"\n"), "host log")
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
