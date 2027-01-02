"""Independently recount the split stock/A2 journals without lab imports."""
import argparse
from bisect import bisect_left
import hashlib
import gzip
import json
from pathlib import Path
import re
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


def packets(log, raw, *, probe=False):
    """Match acknowledgements to disjoint scan intervals in the original journal."""
    n = len(raw)//64
    boundaries = [i//64+1 for i in range(0, len(raw), 64) if raw.startswith(b"M2", i)]
    require(len(raw) == n*64 and len(boundaries) == (2 if probe else 35), "markers")
    lines = log.decode("ascii").splitlines()
    require(bool(lines), "empty relay")
    cpu, process, child = lines.pop().split()
    require(cpu == "cpu" and process.isdecimal() and child.isdecimal(), "cpu")
    done = reserved = peak = copied = echoed = longest = age = 0
    pending = None
    scans = set()
    for line in lines:
        kind, *fields = line.split()
        require(all(x.isdecimal() for x in fields), "packet counter")
        if kind == "finish":
            require(pending is None and fields == [str(done)], "finish")
            pending = n-done
            continue
        start, stop, after, copy, echo, delay = map(int, fields)
        require(kind == "batch" and 1 <= stop-done <= 256 and reserved <= start <= after <= n
                and stop <= start and delay >= copy+echo, "packet")
        phase = bisect_left(boundaries, stop)-1
        if not probe and 2 <= phase < 34 and pending is None and after < boundaries[phase+1]:
            scans.add(phase)
        copied += copy
        echoed += echo
        peak = max(peak, start-done)
        longest = max(longest, echo)
        age = max(age, delay)
        done, reserved = stop, after
    require(pending is not None and done == n and len(scans) == (0 if probe else 32), "drain")
    return dict(records=n, bytes_each_way=len(raw), live_scans=len(scans), batches=len(lines)-1,
                peak=peak, pending=pending, copy_ns=copied, echo_ns=echoed, longest_echo_ns=longest,
                max_residence_ns=age, relay_ns=int(process), peer_us=int(child))


def controls(path):
    results = {"refuse": 10, "exit": 11, "corrupt": 12, "delay": 0}
    with tarfile.open(journal(path), "r:") as archive:
        require(len(set(archive.getnames())) == len(archive.getnames()), "duplicate")
        for mode, status in results.items():
            def read(ext):
                return archive.extractfile(mode+ext).read()

            require(read(".sql") == b"3500003500000\n"*2 and read(".exit") == f"{status}\n".encode(),
                    "fault and retry")
            log = read(".relay")
            if status:
                require(not log, "unexpected ack")
                continue
            with gzip.GzipFile(fileobj=archive.extractfile(mode+".events.gz")) as stream:
                raw = stream.read((32 << 20)+1)
            require(len(raw) == 64*int.from_bytes(read(".count"), "little"), "control size")
            results[mode] = packets(log, raw, probe=True)
            require(results[mode]["longest_echo_ns"] >= 30_000_000, "peer delay")
    return results


def member(archive, name, method, width, mapped, target, row, forwarding=False):
    def read(ext):
        return archive.extractfile(name+ext).read()

    times, reads = scans(read(".sql"))
    require(reads == target == row["profile"] and row["mapped"] is mapped and row["exposed"]
            and min(reads) >= (4425 if name.startswith("cold") else 3319), "work")
    require(read(".settings") == f"190000|16MB|16|off|0|{method}|{width}kB\n".encode(), "settings")
    shots = [masks(read(f".at{i}"), "split") for i in range(0, 33, 8)]
    groups, cpu = recount(shots, method, times, modes=True, fenced=True, reads=True)
    require(groups == row["groups"] and cpu == row["cpu"], "scheduling")
    require(("relay" in row) == (mapped and forwarding), "unexpected relay")
    if mapped:
        with gzip.GzipFile(fileobj=archive.extractfile(name+".events.gz")) as stream:
            raw = stream.read((32 << 20)+1)
        slots = int.from_bytes(read(".count"), "little")
        require(slots == 2*row["operations"]+35, "markers and operations")
        if forwarding:
            require(read(".exit") == b"0\n" and packets(read(".relay"), raw) == row["relay"], "echoes")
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


def pause(line, name, row):
    key, label, start, end = line.split()
    require(key == name and label == "B" and all(re.fullmatch(r"[0-9]{10}\.[0-9]{6}", v)
                                                for v in (start, end)), "restart record")
    us = int(end.replace(".", "")) - int(start.replace(".", ""))
    require(2_000_000 <= us < 3_000_000 and us == row["delay_us"], "pause duration")


def check(root, report, reference, host, *, rehearsal=False):
    request = json.loads((root/"request.json").read_bytes())
    nonce = request["nonce"]
    require((nonce == "0"*32) == rehearsal and (not rehearsal or "unit" in request), "probe identity")
    forwarding = "relay" in request
    require(("relay" in report) == forwarding, "relay mode")
    if forwarding:
        proof = controls(root/"controls")
        digest = hashlib.sha256(json.dumps(proof, sort_keys=True, separators=(",", ":")).encode())
        require(report["relay"] == request["relay"] and report["controls"] == proof
                and request["controls"] == digest.hexdigest(), "controls")
    lines = []
    summary = []
    order = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    refs = reference["cells"]
    require(len(refs) == 4 and ("unit" in request) == ("unit" in report), "scope")
    confirmation = False
    if "unit" in request:
        unit = request["unit"]
        study = "local-rehearsal" if rehearsal else "forward-units-v1"
        if not rehearsal and unit["study"] == "forward-units-v2":
            study = unit["study"]
            confirmation = True
            require(unit["arm"] == "B" and re.fullmatch("[0-9a-f]{64}", unit["window"])
                    and unit["validation"] == "152db1315b1171f13b4d5c0327344bac0b837175ee0f5680220f528135863563",
                    "unqualified schedule")
        require(forwarding and unit == report["unit"] and unit["study"] == study
                and unit["attempt"] in (1, 2) and nonce == report["nonce"]
                and "passed" not in report, "unit identity")
        index = [f"{m}-{w}" for m, w in order].index(unit["name"])
        refs = [refs[index]]
        order = [order[index]]
    for (method, width), cell, ref in zip(order, report["cells"], refs, strict=True):
        require(all((r["method"], r["width"]) == (method, width) for r in (cell, ref)), "order")
        with tarfile.open(journal(root/f"{method}-{width}"), "r:") as archive:
            require(len(set(archive.getnames())) == len(archive.getnames()), "duplicate")
            require(("restarts" in archive.getnames()) == confirmation, "unexpected schedule")
            if confirmation:
                pauses = archive.extractfile("restarts").read().decode().splitlines()
                require(len(pauses) == 24, "pause count")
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
                        if confirmation:
                            pause(pauses.pop(0), name, row)
                        observed = (i, j) in {(1, 1), (2, 0), (3, 1), (4, 0), (5, 1)}
                        samples[-1].append(member(archive, name, method, width, observed, target, row, forwarding))
                result = assess(samples)
                require(result == cell[profile]["cost"], "cost")
                summary.append(dict(method=method, width=width, profile=profile, **result))
            require(next(records, None) is None, "extra receipt")
    require(lines == host.read_text().splitlines() and len(lines) == 72*len(order), "transcript")
    if "unit" in request:
        return dict(unit=unit, nonce=nonce, scans=768, receipts=72, summary=summary)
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
