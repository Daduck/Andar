"""7a frozen synthetic pages and 7b residency evidence. No database URL input."""
import argparse
from collections import OrderedDict
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import tarfile
import tempfile

from . import evidence as e, isolated, pressure, slot

PAGE = 8192
METHODS = ("sync", "worker")
FILES = ("fixture", "fixture_pkey")
BINARY = e.ROOT/"target/release/examples"/("frozen.exe" if os.name == "nt" else "frozen")


def sha(data):
    return hashlib.sha256(data).hexdigest()


def unpack(path):
    e.require(path.stat().st_size <= 64*1024**2, "export budget")
    files = {}
    with tarfile.open(path, "r:") as archive:
        for member in archive:
            e.require(member.isreg() and not member.sparse and member.name not in files
                      and re.fullmatch(r"[a-z_.-]+", member.name), "unsafe member")
            files[member.name] = archive.extractfile(member).read()
    return files


def inspect(files, method, *, rows=50000):
    names = {"checks", "cluster", "map", "method"}
    cluster = files["cluster"].decode().strip()
    e.require(cluster.isdecimal() and files["method"].decode().strip() == method, "identity")
    mapping = {}
    for line in files["map"].decode().splitlines():
        rel, path, size = line.split("|")
        e.require(rel in FILES and rel not in mapping and re.fullmatch(r"base/\d+/\d+", path)
                  and int(size) == len(files[rel+".bin"]) > 0, "relation map")
        mapping[rel] = path
    e.require(len(set(mapping.values())) == 2, "missing or repeated relation")
    raw, offsets, checks = [], {}, []
    for rel in FILES:
        for suffix in ("", "_fsm", "_vm"):
            name = rel+suffix+".bin"
            if name in files:
                names.add(name)
                content = files[name]
                e.require(len(content) % PAGE == 0, "partial page")
                offsets[name] = sum(map(len, raw))//PAGE
                raw.append(content)
                checks.append(sha(content)+"  "+name)
    e.require(sorted(checks) == sorted(files["checks"].decode().splitlines()), "fork manifest")
    observed, plans = [], []
    for workload in ("point", "scan"):
        for phase in ("before", "cold", "warm"):
            stem = workload+"-"+phase
            names.add(stem+".blocks")
            blocks = set()
            for line in files[stem+".blocks"].decode().splitlines():
                rel, block = line.split("|")
                name = rel+".bin"
                e.require(rel in FILES and 0 <= int(block) < len(files[name])//PAGE, "unknown block")
                index = offsets[name]+int(block)
                e.require(index not in blocks, "duplicate block")
                blocks.add(index)
            if phase == "before":
                e.require(not blocks, "fixture already resident")
                continue
            observed.extend(sorted(blocks))
            names.add(stem+".json")
            plan = json.loads(files[stem+".json"])[0]["Plan"]
            node = plan if workload == "point" else plan["Plans"][0]
            e.require(node["Relation Name"] == "fixture" and
                      (node["Node Type"], node["Actual Rows"]) ==
                      (("Index Scan", 1) if workload == "point" else ("Seq Scan", rows)), "SQL plan")
            plans.append(dict(workload=workload, phase=phase, resident=len(blocks),
                              hits=plan["Shared Hit Blocks"], reads=plan["Shared Read Blocks"]))
    e.require(set(files) == names and observed, "unexpected or empty export")
    data = b"".join(raw)
    manifest = dict(cluster=cluster, mapping=mapping, offsets=offsets, checks=checks)
    trace = "".join(f"{i}\n" for i in observed).encode()
    report = dict(generation=int(e.digest(manifest)[:16], 16), pages=len(data)//PAGE,
                  padding=(len(data)//PAGE) % 2, observations=len(observed), unique=len(set(observed)),
                  heap=len(files["fixture.bin"])//PAGE, index=len(files["fixture_pkey.bin"])//PAGE,
                  plans=plans, manifest=manifest)
    return report, data, trace


def oracle(path, report, action):
    args = [str(report[k]) for k in ("generation", "pages", "observations")]
    result = subprocess.check_output([BINARY, action, *args], cwd=path, text=True, timeout=60)
    e.require(result.strip() == " ".join(args), "reader output")


def lru(indices, slots):
    cache = OrderedDict()
    history = []
    for index in indices:
        history.append("H" if index in cache else "M")
        cache[index] = True
        cache.move_to_end(index)
        if len(cache) > slots:
            cache.popitem(last=False)
    return "".join(history)


def cached(path, report):
    indices = [int(i) for i in (path/"observed.txt").read_text().splitlines()]
    args = [str(report[k]) for k in ("generation", "pages", "observations")]
    results = []
    for cap in (1, 4):
        cmd = [BINARY, "cache"+str(cap), *args]
        first, second = [subprocess.check_output(cmd, cwd=path, text=True, timeout=60) for _ in range(2)]
        e.require(first == second, "cache replay")
        used, slots, history = first.split()
        e.require(0 < int(slots)*PAGE <= int(used) <= cap*1024**2, "allocation")
        e.require(history == lru(indices, int(slots)), "hit history")
        results.append(dict(cap=cap, slots=int(slots), used=int(used),
                            hits=history.count("H"), misses=history.count("M")))
    return results


def challenge(path, report):
    """Damage disposable copies only. A crash is not a successful rejection."""
    snapshot = (path/"frozen.v1").read_bytes()
    raw = (path/"pages.bin").read_bytes()
    trace = (path/"observed.txt").read_bytes()
    with tempfile.TemporaryDirectory(dir=path) as tmp:
        folder = Path(tmp)
        def reject(message, data=snapshot, source=raw, generation=report["generation"]):
            (folder/"frozen.v1").write_bytes(data)
            (folder/"pages.bin").write_bytes(source)
            (folder/"observed.txt").write_bytes(trace)
            result = subprocess.run([BINARY, "verify", str(generation), str(report["pages"]),
                                     str(report["observations"])], cwd=folder, capture_output=True, timeout=30)
            e.require(result.returncode == 1 and message in result.stderr, "unexpected rejection")

        reject(b"wrong snapshot", generation=report["generation"] ^ 1)
        reject(b"wrong snapshot", data=snapshot[:-1])
        reject(b"wrong snapshot", data=snapshot+b"x")
        reject(b"checksum mismatch", data=snapshot[:32]+bytes([snapshot[32]^1])+snapshot[33:])
        reject(b"page mismatch", source=bytes([raw[0]^1])+raw[1:])
        reject(b"page count", source=raw[:-PAGE])


def check(path, method, pack=False):
    archive = path/"output"
    digest = sha(archive.read_bytes())
    if not pack:
        e.require(digest == pressure.read(path/"pin.json")["archive"], "export changed")
    report, raw, observed = inspect(unpack(archive), method)
    if pack:
        pressure.save(path/"pin.json", dict(archive=digest))
        (path/"pages.bin").write_bytes(raw)
        (path/"observed.txt").write_bytes(observed)
        oracle(path, report, "pack")
    e.require((path/"pages.bin").read_bytes() == raw and (path/"observed.txt").read_bytes() == observed,
              "replay source mismatch")
    oracle(path, report, "verify")
    challenge(path, report)
    e.require(sha(archive.read_bytes()) == digest, "export changed during verification")
    record = dict(report, snapshot=sha((path/"frozen.v1").read_bytes()), archive=digest)
    if pack:
        pressure.save(path/"result.json", record)
    e.require(record == pressure.read(path/"result.json"), "receipt mismatch")
    return record


def study(root, run=False):
    if run:
        isolated.prepare(root)
    script = (pressure.SQL/"frozen.sh").read_text(encoding="utf-8")
    records = {}
    for method in METHODS:
        path = root/method
        if run:
            path.mkdir()
            isolated.execute(path, 512, 300, "method="+method+"\n"+script, b"")
        records[method] = check(path, method, run)
    e.require(len({r["generation"] for r in records.values()}) == 2 and
              len({r["manifest"]["cluster"] for r in records.values()}) == 2, "not independent")
    return records


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--run", action="store_true")
    parser.add_argument("--cache", action="store_true")
    args = parser.parse_args()
    with slot.exclusive():
        records = study(args.root, args.run)
        if args.cache:
            records = {m: cached(args.root/m, r) for m, r in records.items()}
        print(e.encode(records))
