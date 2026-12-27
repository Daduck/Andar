"""Check native worker overlap, complete answers and observed cache order."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import subprocess
import tempfile

from check import invoke, require, WORKLOADS

POLICY = "weigh-3"
WARM = 20000


def decode(raw, trace, depth, check):
    total = (len(trace)-44)//16
    width = 40 if check else 24
    require(len(raw) == 40 + total*width, "truncated samples")
    size, warm, elapsed, peak, rss = struct.unpack_from("<5Q", raw)
    require(0 < size <= 32 << 20 and warm and elapsed and 0 < rss <= 2 << 30, "resources")
    require((1 if depth == 1 else 2) <= peak <= depth, "no concurrent source work")
    order = bytearray(total*12) if check else None
    samples = [None]*total
    for j, (i, code, a, b, *ticks) in enumerate(
            struct.iter_unpack("<IIQQQQ" if check else "<IIQQ", memoryview(raw)[40:])):
        k = i if j < WARM else i+WARM
        require(k < (WARM if j < WARM else total) and not samples[k] and b >= a
                and code <= 65539, "invalid sample")
        samples[k] = (code, a, b)
        if check:
            struct.pack_into("<III", order, k*12, *ticks, code)
    return dict(cache_bytes=size, overlap=peak, peak_rss_bytes=rss,
                warm_seconds=warm/1e9, seconds=elapsed/1e9), samples, order


def prepare(root, bench, rust, blood, seed, workload, depth, policy=POLICY):
    allocation = json.loads(invoke(bench, root, "__preflight", root, "small", seed, workload, depth, policy))
    slots = allocation[policy][1]
    for ext in ("trace", "oracle"):
        shutil.copyfile(root / ("mixed." + ext), root / ("input." + ext))
    trace = (root / "input.trace").read_bytes()
    raw = invoke(blood, root, "validate", policy, slots, depth)
    meta, samples, order = decode(raw, trace, depth, True)
    subprocess.run([rust, "observed", policy, str(slots)], cwd=root, input=order,
                   check=True, timeout=30)
    if depth == 1:
        expected = invoke(rust, root, "replay", policy, slots)
        require(b"".join(struct.pack("<I", row[0]) for row in samples) == expected, "D1 parity")
    return trace, order, dict(policy=policy, slots=slots, depth=depth, workload=workload,
                               input_sha256=hashlib.sha256(trace).hexdigest(),
                               order_sha256=hashlib.sha256(order).hexdigest(),
                               shared=sum(row[0] == 65539 for row in samples),
                               overlap=meta["overlap"], cache_bytes=meta["cache_bytes"])


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("bench", "rust", "blood", "out"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    bench, rust, blood = (p.resolve(strict=True) for p in (args.bench, args.rust, args.blood))
    require(shutil.disk_usage(args.out.parent).free >= 2 << 30, "disk")
    args.out.mkdir()
    with tempfile.TemporaryDirectory(dir=args.out.resolve()) as tmp:
        root = Path(tmp) / "snapshot"
        for seed, names, depths in ((921011, WORKLOADS, (1, 16)), (42, ("mixed",), (4,))):
            case = root.with_name(str(seed))
            invoke(bench, Path(tmp), "__prepare", case, "small", seed, "--snapshot")
            for workload in names:
                for depth in depths:
                    trace, order, meta = prepare(case, bench, rust, blood, seed, workload, depth)
                    stem = args.out / f"{workload}-{depth}"
                    stem.with_suffix(".bin").write_bytes(order)
                    stem.with_suffix(".json").write_text(json.dumps(meta, sort_keys=True), encoding="utf-8")
                    print(workload, depth, meta["overlap"], meta["shared"], flush=True)
            if seed == 921011:
                # Reject one modified ordering and propagate a shared read failure.
                damaged = bytearray(order)
                struct.pack_into("<I", damaged, 0, 0)
                bad = subprocess.run([rust, "observed", POLICY, str(meta["slots"])], cwd=case,
                                     input=damaged, capture_output=True, timeout=30)
                require(bad.returncode == 1, "damaged order")
                block = struct.unpack_from("<I", trace, 56)[0]
                with (case / "pages.andar").open("r+b") as f:
                    f.seek(32+8200*block)
                    byte = f.read(1)
                    f.seek(-1, 1)
                    f.write(bytes([byte[0] ^ 1]))
                invoke(blood, case, "validate", POLICY, meta["slots"], 16, reject=True)


if __name__ == "__main__":
    main()
