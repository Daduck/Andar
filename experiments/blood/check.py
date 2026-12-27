"""Offline differential check for the isolated 4g simulator. No benchmark timings."""
import argparse
from collections import Counter
import hashlib
import json
from pathlib import Path
import random
import struct
import subprocess
import tempfile

POLICIES = ("lru", "clock", "q2", "second-4096-8", "weigh-3")
WORKLOADS = ("mixed", "repeat", "alone", "alternate", "uniform", "shift-during",
             "shift-after", "overlap", "partial", "range-2049", "range-2112", "range-2176")
HERE = Path(__file__).resolve().parent


def require(ok, message):
    if not ok:
        raise ValueError(message)


def invoke(exe, root, *args, reject=False):
    run = subprocess.run([exe, *map(str, args)], cwd=root, capture_output=True, timeout=60)
    if reject:
        require(run.returncode in (1, 2) and not run.stdout, "expected clean rejection")
    elif run.returncode:
        raise ValueError(f"{exe.name} {args} failed: {run.stderr[:300]!r}")
    return run.stdout


def fixture(root, keys):
    trace = bytearray(struct.pack("<8s7IQ", b"ANDTRC02", 2, 1, 8192, 65536, 2048, 100000, 0, 42))
    answers = bytearray()
    for i, key in enumerate(keys):
        db, block = "AB".index(key[0])+1, int(key[1:])
        trace.extend(struct.pack("<IIII", i, db, 1, block))
        answers.extend(struct.pack("<Q", (db << 48) | (1 << 32) | block))
    (root / "input.trace").write_bytes(trace)
    (root / "input.oracle").write_bytes(answers)


def paired(root, engines, policy, slots, expected=None):
    outputs = [invoke(exe, root, "replay", policy, slots) for exe in engines]
    require(len(outputs[0])*2 == (root / "input.oracle").stat().st_size, "decision count")
    for exe, result in zip(engines, outputs):
        if result != outputs[0] or (expected is not None and result != expected):
            reference = outputs[0] if expected is None else expected
            first = next((i//4 for i, (a, b) in enumerate(zip(result, reference)) if a != b), None)
            raise ValueError(f"{exe.name} {policy}/{slots} differs at request {first}")
    return outputs[0]


def small(root, engines):
    vectors = (HERE / "vectors.jsonl").read_text(encoding="utf-8").splitlines()
    for line in vectors:
        case = json.loads(line)
        fixture(root, case["keys"])
        paired(root, engines, case["policy"], case["slots"],
               b"".join(struct.pack("<I", c) for c in case["codes"]))
    rng = random.Random(42)
    for count in (1, 2, 7, 8, 19, 63):
        keys = [rng.choice("AB") + str(rng.choice((0, 4096, 32767, 2763, rng.randrange(50))))
                for _ in range(8192)]
        fixture(root, keys)
        for policy in POLICIES:
            paired(root, engines, policy, count)
    for file, pos in (("trace", 0), ("trace", 16), ("trace", 44), ("trace", 48),
                      ("trace", 52), ("trace", 59), ("oracle", 3), ("trace", None),
                      ("oracle", None)):
        fixture(root, ["A0", "B0"])
        path = root / ("input." + file)
        data = bytearray(path.read_bytes())
        if pos is None:
            data.pop()
        else:
            data[pos] ^= 128
        path.write_bytes(data)
        for exe in engines:
            invoke(exe, root, "replay", "lru", 1, reject=True)
    print(f"Passed {len(vectors)} hand cases, 30 collision traces and 9 negative cases", flush=True)


def summarize(data, codes):
    totals = Counter()
    for i, (code,) in enumerate(struct.iter_unpack("<I", codes)):
        if i < 20000:
            continue
        stream = "ab"[data[44+16*i+4]-1]
        totals[stream + ("_hits" if code == 1 else "_misses")] += 1
        totals[stream + "_bypass"] += code == 0
        totals[stream + "_admissions"] += code >= 2
        totals["evictions"] += code >= 3
    totals["source_bytes"] = (totals["a_misses"] + totals["b_misses"]) * 8192
    return dict(totals)


def matrix(root, engines, output):
    rust, blood = engines
    capacities = {}
    for policy in POLICIES:
        for mib in (16, 24, 32):
            pair = [list(map(int, invoke(exe, root, "capacity", policy, mib).split())) for exe in engines]
            for size, slots in pair:
                require(8192*slots < size <= mib << 20 and 0 < slots <= 4096, "capacity")
            capacities[policy, mib] = pair
    for workload in WORKLOADS:
        case = root / workload
        invoke(rust, root, "generate", case, workload, 921011)
        data = (case / "input.trace").read_bytes()
        for policy in POLICIES:
            for mib in (16, 24, 32):
                pair = capacities[policy, mib]
                # Each capacity is replayed by both engines, twice.
                for slots in dict.fromkeys(cap[1] for cap in pair):
                    codes = paired(case, engines, policy, slots)
                    paired(case, engines, policy, slots, codes)
                    row = dict(workload=workload, policy=policy, mib=mib, slots=slots,
                               rust=pair[0], blood=pair[1], trace=hashlib.sha256(data).hexdigest(),
                               decisions=hashlib.sha256(codes).hexdigest(), **summarize(data, codes))
                    print(json.dumps(row, sort_keys=True), file=output, flush=True)
        print(workload, "matched", flush=True)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("rust", type=Path)
    parser.add_argument("blood", type=Path)
    parser.add_argument("--out", type=Path, help="fresh private JSONL file for the full matrix")
    args = parser.parse_args()
    engines = [path.resolve(strict=True) for path in (args.rust, args.blood)]
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        small(root, engines)
        if args.out:
            with args.out.open("x", encoding="utf-8", newline="\n") as out:
                matrix(root, engines, out)


if __name__ == "__main__":
    main()
