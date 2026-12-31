"""Recount memory trials from raw files independently of the lab readers."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
from statistics import median
import tarfile

from .check_limits import digest, endpoints
from .check_stock import journal, masks, recount, require


def plan(doc, mode, ref, *, large=False):
    aggregate = doc[0]["Plan"]
    node, = aggregate["Plans"]
    require(aggregate["Node Type"] == "Aggregate" and aggregate["Actual Rows"] == 1
            and node["Node Type"] == "Seq Scan" and node["Relation Name"] == "fixture"
            and node["Actual Rows"] == (2000000 if large else 1000000) and node["Actual Loops"] == 1
            and node["Shared Read Blocks"] == (8850 if large else 4425) and node["Shared Hit Blocks"] == 0
            and "Execution Time" not in doc[0], "scan shape")
    count = node["I/O Count"]
    sample = dict(count=count, waits=node["I/O Waits"], capacity=node["Prefetch Capacity"],
                  peak=node["Max Prefetch Distance"], distance=round(node["Average Prefetch Distance"]*1000))
    require(count == ref["count"] and sample["capacity"] == ref["capacity"]
            and node["Average I/Os In Progress"] == 1, "read width")
    if mode == "p":
        require("Andar IO" not in node, "stock")
        return sample
    require(node["Andar mode"] == ord(mode), "treatment")
    ranges = bytearray()
    position = ahead = largest = 0
    flags = []
    for item in node["Andar IO"].split():
        block, size, lead, mask = map(int, item.split(":"))
        require(block == position and 0 < size <= ref["largest"] and 0 <= mask < 64
                and 0 <= lead <= ref["capacity"], "range")
        ranges.extend(block.to_bytes(4, "little")+size.to_bytes(4, "little"))
        largest = max(largest, size)
        position += size
        ahead += lead != 0
        flags.append(mask)
    require(position == 4425 and len(flags) == count and
            sum(f % 4 != 0 for f in flags) == sample["waits"]
            and hashlib.sha256(ranges).hexdigest() == ref["sequence"], "sequence")
    return dict(**sample, sequence=ref["sequence"], flags=flags, ahead=ahead, largest=largest)


def member(read, index, m, mb, width, mode, ref, retained=False, placement=None, *, large_reads=None):
    large = large_reads is not None
    heap, total = (8850, "14000007000000") if large else (4425, "3500003500000")
    raw = read(f"{index}.sql").decode("ascii")
    config, raw = raw.split("\n", 1)
    require(json.loads(config) == ["190000", f"{mb}MB", "100", "1", "off", "0", "worker",
                                   f"{width}kB"] and (m["mode"], m["width"]) == (mode, width),
            "settings")
    decoder = json.JSONDecoder()
    times = []
    for i in range(1 if mode == "p" else 33):
        doc, end = decoder.raw_decode(raw)
        raw = raw[end:].lstrip()
        require(plan(doc, mode, ref, large=large) == (m["warmup"] if i == 0 else m["io"][i-1]), "IO")
    if mode == "p":
        lines = raw.splitlines()
        require(len(lines) == 98, "response count")
        base, hits = json.loads(lines[0])
        expected = [4425]*32
        if large:
            expected = large_reads
            require(m["mb"] == mb and m["reads"] == expected, "large reads")
        elif retained:
            expected = [4425-32*i for i in range(1, 33)] if mb == 16 else [0]*32
            require(m["mb"] == mb and m["reads"] == expected, "retained identity")
        for i in range(32):
            answer, duration, counters = lines[1+3*i:4+3*i]
            base += expected[i]
            hits += heap-expected[i]
            require(json.loads(counters) == [base, hits] and answer == total,
                    "answer or exposure")
            value = Decimal(duration.removeprefix("Time: ").removesuffix(" ms"))*1000
            require(duration == f"Time: {value/1000:.3f} ms" and value > 0, "time format")
            times.append(int(value))
        require(times == m["us"], "client timing")
        raw = lines[-1]
    require(raw.strip() == total, "sum")
    shots = [read(f"{index}.at{edge}") for edge in range(0, 33, 8)]
    if placement:
        shots = [masks(s, placement) for s in shots]
    groups, backend = recount(shots, "worker", times, modes=True, fenced=True, reads=True,
                              resident=(retained and mb == 256) or large_reads == [0]*32)
    require(groups == m["groups"], "scheduler")
    result = {}
    for lo, hi in ((0, 32), (0, 8), (8, 32)):
        totals = endpoints(shots[lo//8:hi//8+1], groups[lo//8:hi//8], backend if hi-lo == 32 else {},
                           reads=True)
        result[f"{lo+1}-{hi}"] = totals["backend_cpu_ns"]+totals["worker_cpu_ns"]
    return result


def compare_placement(pairs):
    result = {}
    for pair in pairs:
        for i, j in ((0, 8), (8, 32), (0, 32)):
            k = f'{pair["width"]}-{pair["step"]}-{i+1}-{j}'
            r = result.setdefault(k, dict(drift=[], voluntary=[], involuntary=[]))
            a, b = [sum(m["us"][i:j]) for m in pair["members"]]
            r["drift"].append((b-a)*100/a)
            for name in ("voluntary", "involuntary"):
                x, y = [sum(g["backend"][name] for g in m["groups"][i//8:j//8]) for m in pair["members"]]
                r[name].append(0 if x == y or a == b else 1 if (x < y) == (a < b) else -1)
    for r in result.values():
        require(len(r["drift"]) == 6, "placement controls")
        r["median_abs"] = median(abs(v) for v in r["drift"])
    return result


def compare_sql(pairs, retained=False, fixed_limit=False, large=False):
    result = {}
    labels = ("24", "128") if retained else ("16", "128")
    if fixed_limit:
        labels = ("16-128", "32-64")
    if large:
        labels = ("cold", "stream")
    for i, size in enumerate(labels):
        values, controls, means = [], [], []
        for j, p in enumerate(pairs[i::2]):
            a, b = [sum(m["us"]) for m in p["members"]]
            if j < 6:
                controls.append(100*(b-a)/a)
            else:
                axis = "mb" if retained or fixed_limit or large else "width"
                first, second = sorted(p["members"], key=lambda m: m[axis])
                a, b = sum(first["us"]), sum(second["us"])
                means.append([a/32000, b/32000])
                values.append(100*(a-b)/a)
        v = sorted(values)
        quartiles = [(3*v[1]+v[2])/4, (v[2]+v[3])/2, (v[3]+3*v[4])/4]
        stable = max(map(abs, controls)) <= 5
        result[size] = dict(controls=controls, stable=stable, means_ms=means, improvement=values,
                            quartiles=quartiles, qualified_gain=stable and quartiles[1] >= 5 and v[1] > 0)
    return result


def compare_cpu(pairs, costs):
    changes, passed = {}, {}
    for p, pair in zip(pairs, costs, strict=True):
        a, b = sorted(p["members"], key=lambda m: m["mode"], reverse=True)
        for label in pair["n"]:
            first, last = map(int, label.split("-"))
            def counts(member):
                rows = member["io"][first-1:last]
                flags = [f for row in rows for f in row["flags"]]
                return dict(ahead=sum(row["ahead"] for row in rows), signal=sum(bool(f & 32) for f in flags),
                            waits=sum(f % 4 != 0 for f in flags), cpu=pair[member["mode"]][label],
                            count=len(flags))
            x, y = counts(a), counts(b)
            require(x["count"] == y["count"], "work")
            delta = {k: 100*(y[k]-x[k])/x[k if k == "cpu" else "count"]
                     for k in ("cpu", "ahead", "signal", "waits")}
            changes.setdefault(f'{p["mb"]}-{p["step"]}-{label}', []).append(delta)
    for k in ("16-24", "16-128", "128-24", "128-128"):
        values = changes[k+"-1-32"]
        if k == "16-128":
            passed[k] = max(abs(median(x[col] for x in values)) for col in ("signal", "waits", "cpu")) < 10
        else:
            passed[k] = sum(v["cpu"] >= 5 and v["ahead"] <= -40 and v["waits"] >= 40
                            and v["signal"] >= 40 for v in values) >= 5
    return dict(changes=changes, passed=passed)


def check(root, report, reference, host):
    meta = json.loads((root/"request.json").read_bytes())
    study = meta["study"]
    large = study == "large"
    retained = study == "retained"
    profile = "stream" if retained else "cold"
    require(study == report["study"] and study in ("cpu", "sql", "retained", "fixed", "placement", "large") and
            meta["reference"] == report["reference"] == digest(reference)
            and meta["build"] == report["build"] == json.loads((root/"build.json").read_bytes()),
            "study identity")
    require(len(set(meta["nonces"])) == len(meta["nonces"]) == len(report["pairs"]) == 24, "pairs")
    with tarfile.open(journal(root), "r:") as archive:
        def read(name):
            return archive.extractfile(name).read()

        require(len(archive.getnames()) == len(set(archive.getnames())) == 290, "archive")
        require(read("builds").decode().splitlines() == [
            "793ca5d2f492672ceb7fc00141ab87a2797eab02e32172893d054938a093b55f  local/bin/postgres",
            "40970a4cdc57b5b0f8066f751cd0f4c17690b8d30d496ccd7c143f8d32efdffe  local/bin/diagnostic"],
            "binaries")
        raw = read("activity")
        require(raw == host.read_bytes().replace(b"\r\n", b"\n"), "host log")
        lines = raw.decode("ascii").splitlines()
        require(len(lines) == 144, "receipt count")
        samples = gap = 0
        costs = []
        for number, p in enumerate(report["pairs"]):
            i, fixed = (number//2) % 6, ((24, 128) if retained else (16, 128))[number%2]
            step = (("24", "128") if study == "cpu" else ("aa", "ab"))[number//12]
            axis = "width" if retained else "mb"
            if large:
                profile = ("cold", "stream")[number%2]
                axis, fixed = "profile", profile
            if study == "placement":
                i = number//4
                axis, fixed = "width", (24, 128)[number%2]
                step = ("free", "split")[(number//2+i)%2]
            if study == "fixed":
                axis = "contrast"
                fixed = ("16-128", "32-64")[number%2]
            require((p["ordinal"], p[axis], p["step"]) == (i, fixed, step)
                    and len(p["members"]) == 2, "order")
            pair = {}
            for side, m in enumerate(p["members"]):
                index = 2*number+side
                mode = "p" if study != "cpu" else "nh"[(i+side)%2]
                limits = (16, 256) if retained else (24, 128)
                value = int(step) if study == "cpu" else limits[(i+(side if step == "ab" else 0))%2]
                mb, width = (value, fixed) if retained else (fixed, value)
                if study == "fixed":
                    choices = ((16, 128), (32, 64))[number%2]
                    width = 128
                    mb = choices[(i if step == "aa" else i+side)%2]
                    require(m["mb"] == mb, "memory budget")
                if study == "placement":
                    mb, width = 16, fixed
                if large:
                    mb, width = (128, 512)[(i+(side if step == "ab" else 0))%2], 128
                nonce = meta["nonces"][number]
                for edge in ("open", "begin", "end"):
                    key, status, n, interval, span, cpu = lines.pop(0).split()
                    require(key == f"{nonce}:worker-{width}-{profile}-{i%3}-{side}:{edge}" and
                            re.fullmatch("[0-9a-f]{32}", nonce) and status == "clear" and
                            0 < int(n) and 0 <= int(interval) <= 500 and 0 <= int(cpu) <= 100 and
                            int(interval) <= int(span) <= int(n)*int(interval), "receipt")
                    samples += int(n)
                    gap = max(gap, int(interval))
                mask = step if study == "placement" else None
                expected = None
                if large:
                    mask = "split"
                    rows = reference["profiles"][str(mb)]
                    ref = rows[0]["warm"]
                    expected = rows[0]["reads"]
                    require(len(rows) == 2 and len(expected) == 32 and
                            all(r["width"] == width and r["reads"] == expected for r in rows) and
                            (all(6638 <= x <= 8850 for x in expected) if mb == 128 else expected == [0]*32),
                            "large reference")
                    if profile == "cold":
                        expected = [8850]*32
                elif retained:
                    rows = reference["profiles"][str(mb)]
                    require(all(row["reads"] == m["reads"] for row in rows), "profile")
                    ref = next(row["warm"] for row in rows if row["width"] == width)
                else:
                    ref = reference["orders"][0][f"{mb}-{width}n"][0]
                pair[mode] = member(read, index, m, mb, width, mode, ref, retained,
                                    mask, large_reads=expected)
            costs.append(pair)
    require((samples, gap) == (report["samples"], report["gap"]), "host counters")
    if study == "placement":
        result = compare_placement(report["pairs"])
    elif study == "cpu":
        result = compare_cpu(report["pairs"], costs)
    else:
        result = compare_sql(report["pairs"], retained, study == "fixed", large)
    require(report["summary"] == result, "decision")
    return dict(study=study, scans=1536, boundaries=240, samples=samples, gap=gap, summary=result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "report", "reference", "host"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(json.dumps(check(args.root, json.loads(args.report.read_bytes()),
                           json.loads(args.reference.read_bytes()), args.host), sort_keys=True))
