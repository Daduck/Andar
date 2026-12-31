"""Recount the fixed-width intervention without using the experiment reader."""
import argparse
from fractions import Fraction
import hashlib
import json
from pathlib import Path
import re
import tarfile

from .check_limits import digest, endpoints
from .check_stock import journal, recount, require, scans


def decode(raw, samples, mode, expected):
    require(re.findall(rb'"Andar mode":\s*(\d+)', raw) == [str(ord(mode)).encode()]*33, "mode")
    traces = re.findall(rb'"Andar IO":\s*"([^"]*)"', raw)
    require(len(traces) == len(samples) == 33, "traces")
    for record, scan, ref in zip(traces[1:], samples[1:], expected, strict=True):
        sequence, ahead, flags = bytearray(), 0, []
        for entry in record.split():
            block, length, lead, mask = map(int, entry.split(b":"))
            sequence.extend(block.to_bytes(4, "little"))
            sequence.extend(length.to_bytes(4, "little"))
            require(0 <= lead <= scan["capacity"] and 0 <= mask < 64 and
                    (mask & 4 == 0 or mask & 1) and (mask & 8 == 0 or mask & 4) and
                    (mask & 48 == 0 or mask & 8), "flags")
            ahead += int(lead != 0)
            flags.append(mask)
        require(hashlib.sha256(sequence).hexdigest() == ref["sequence"] and
                len(flags) == ref["starts"] == scan["count"] and
                sum(f % 4 != 0 for f in flags) == scan["waits"], "reference sequence")
        scan.update(ahead=ahead, flags=flags, sequence=ref["sequence"])
    return samples[1:]


def window(data, start, end):
    rows, shots, groups = data
    rows = rows[start:end]
    totals = endpoints(shots[start//8:end//8+1], groups[start//8:end//8], {}, reads=True)
    flags = [mask for r in rows for mask in r["flags"]]
    result = dict(count=len(flags), scans=len(rows), switches=totals["backend_voluntary"],
                  cpu=totals["backend_cpu_ns"]+totals["worker_cpu_ns"], births=totals["births"],
                  immediate=flags.count(0))
    for k in ("ahead", "waits", "distance"):
        result[k] = sum(row[k] for row in rows)
    for shift, key in enumerate(("sync", "aio", "latch", "os", "signal"), 1):
        result[key] = sum((flag >> shift) & 1 for flag in flags)
    return result


def verdict(bins, profile):
    def changes(p, key):
        a, b = p["normal"], p["other"]
        return Fraction(b[key]-a[key], a["cpu"] if key == "cpu" else a["count"])

    matched = sum(-changes(row, "ahead") >= Fraction(2, 5) and
                  min(changes(row, "signal"), changes(row, "waits")) >= Fraction(2, 5) and
                  changes(row, "cpu") >= Fraction(1, 20) for row in bins[profile+"-24"])
    within = {}
    for key in ("waits", "signal", "cpu"):
        values = sorted(changes(p, key) for p in bins[profile+"-128"])
        within[key] = abs(values[1]+values[2]) < Fraction(1, 5)
    return dict(matched=matched, within=within, passed=matched >= 3 and all(within.values()))


def check(root, report, reference, overlap, host):
    meta = json.loads((root/"request.json").read_bytes())
    require(meta["stage"] == "demand-check" and meta["width_report"] == digest(reference)
            and meta["build"] == json.loads((root/"build.json").read_bytes()), "request")
    refs = {c["width"]: c["buffers"]["16"] for c in reference["cells"]}
    require(len(set(meta["nonces"])) == len({c["generation"] for c in report["cells"]}) == 4,
            "unique cells")
    transcript = bytearray()
    bins = {label: {} for label in ("1-32", "1-8", "9-32")}
    for reverse, cell, nonce, index in zip([False, True]*2, report["cells"], meta["nonces"], range(4), strict=True):
        first = 128 if reverse else 24
        require(cell["width"] == first and cell["method"] == "worker", "schedule")
        with tarfile.open(journal(root/f"cell-{index}"), "r:") as t:
            def read(name):
                return t.extractfile(name).read()

            require(read("stage") == b"demand-check\n" and read("cell") == f"worker {first} 1\n".encode()
                    and read("builds").decode().splitlines() == meta["diagnostic"]["builds"], "identity")
            transcript.extend(read("activity"))
            lines = read("activity").decode().splitlines()
            for profile in ("stream", "cold"):
                for i, pair in enumerate(cell[profile]):
                    step = ("normal", "24", "128")[2-i if reverse else i]
                    schedule = [(24, "n"), (128, "n")] if step == "normal" else [(int(step), m) for m in "nh"]
                    if reverse:
                        schedule.reverse()
                    results = []
                    for j, ((width, mode), m) in enumerate(zip(schedule, pair, strict=True)):
                        label = f"{profile}-{i}-{j}"
                        for edge in ("open", "begin", "end"):
                            key, state, n, gap, span, cpu = lines.pop(0).split()
                            require(key == f"{nonce}:worker-{width}-{label}:{edge}" and state == "clear"
                                    and int(n) > 0 and 0 <= int(gap) <= 500 and 0 <= int(cpu) <= 100
                                    and int(gap) <= int(span) <= int(n)*int(gap), "activity")
                        require(m["mode"] == mode and m["width"] == width and read(label+".settings") ==
                                f"190000|16MB|1|off|0|worker|{width}kB\n".encode(), "settings")
                        raw = read(label+".sql")
                        samples = []
                        times, pages = scans(raw, timed=False, io=samples)
                        trace = overlap["overlap"][f"worker-{width}-16-{profile}"]
                        rows = decode(raw, samples, mode, trace)
                        require(rows == m["io"] and m["profile"] == pages == refs[width][profile]["profile"],
                                "I/O samples")
                        shots = [read(label+f".at{k}") for k in range(0, 33, 8)]
                        groups, backend = recount(shots, "worker", times, modes=True, fenced=True, reads=True)
                        require(groups == m["groups"] and backend == m["cpu"], "samples")
                        results.append((rows, shots, groups))
                    if reverse:
                        results.reverse()
                    for start, end in ((0, 32), (0, 8), (8, 32)):
                        x, y = [window(result, start, end) for result in results]
                        bins[f"{start+1}-{end}"].setdefault(profile+"-"+step, []).append(
                            dict(normal=x, other=y, reversed=reverse))
            require(not lines, "extra receipts")
    require(transcript == host.read_bytes().replace(b"\r\n", b"\n"), "host log")
    expected = dict(windows=bins, verdict={p: verdict(bins["1-32"], p) for p in ("stream", "cold")})
    require(report["summary"] == expected, "decision")
    return dict(scans=1536, boundaries=240, receipts=144, summary=expected)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "report", "reference", "overlap", "host"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.root, json.loads(args.report.read_bytes()), json.loads(args.reference.read_bytes()),
                           json.loads(args.overlap.read_bytes()), args.host), sort_keys=True))
