"""Fresh, disposable snapshot qualification. Never accepts an existing data directory."""
import argparse
import hashlib
import json
from pathlib import Path
import shutil
import struct
import tempfile

from check import invoke, require, WORKLOADS, POLICIES

SEED = 921011


def preflight(root, bench, blood, rust, seed, workload, policies):
    allocated = json.loads(invoke(bench, root, "__preflight", root, "small", seed, workload, 1, *policies))
    for ext in ("trace", "oracle"):
        shutil.copyfile(root / ("mixed." + ext), root / ("input." + ext))
    result = {}
    for policy in policies:
        slots = allocated[policy][1]
        codes = invoke(blood, root, "file", policy, slots)
        reference = (invoke(rust, root, "replay", policy, slots) if slots else
                     bytes((root / "input.oracle").stat().st_size//2))
        require(codes == reference, f"file decisions for {policy}/{workload}")
        result[policy] = hashlib.sha256(codes).hexdigest()
    return result


def negative(root, bench, blood, workload):
    data = root / "pages.andar"
    trace = (root / "input.trace").read_bytes()
    first = struct.unpack_from("<I", trace, 56)[0]
    offset = 32 + first * 8200

    def reject():
        invoke(blood, root, "file", "direct", 0, reject=True)
        invoke(blood, root, "file", "weigh-3", 4047, reject=True)
        invoke(bench, root, "__preflight", root, "small", SEED, workload, 1, "direct", reject=True)

    def digest():
        with data.open("rb") as f:
            h = hashlib.sha256()
            for chunk in iter(lambda: f.read(1 << 20), b""):
                h.update(chunk)
            return h.digest()

    original = digest()
    for pos in (0, 8, 12, 16, 24, offset, offset+8191, offset+8192):
        with data.open("r+b") as f:
            f.seek(pos)
            byte = f.read(1)
            f.seek(pos)
            f.write(bytes([byte[0] ^ 1]))
        reject()
        with data.open("r+b") as f:
            f.seek(pos)
            f.write(byte)
    with data.open("r+b") as f:
        f.seek(offset)
        record = f.read(8200)
        f.seek(offset + 8200)
        other = f.read(8200)
        f.seek(offset)
        f.write(other)
    reject()
    with data.open("r+b") as f:
        f.seek(offset)
        f.write(record)
        f.seek(-1, 2)
        last = f.read(1)
        f.truncate(f.tell()-1)
    reject()
    with data.open("ab") as f:
        f.write(last + b"x")
    reject()
    with data.open("r+b") as f:
        f.truncate(data.stat().st_size-1)
    require(digest() == original, "fixture restoration")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("bench", "rust", "blood", "out"):
        parser.add_argument(key, type=Path)
    args = parser.parse_args()
    bench, rust, blood = (p.resolve(strict=True) for p in (args.bench, args.rust, args.blood))
    require(shutil.disk_usage(args.out.parent).free >= 2 << 30, "disk")
    with tempfile.TemporaryDirectory(dir=args.out.parent.resolve()) as tmp, \
            args.out.open("x", encoding="utf-8", newline="\n") as out:
        root = Path(tmp) / "snapshot"
        invoke(bench, Path(tmp), "__prepare", root, "small", SEED, "--snapshot")
        for workload in WORKLOADS:
            checks = preflight(root, bench, blood, rust, SEED, workload, ("direct", *POLICIES))
            print(json.dumps(dict(workload=workload, decisions=checks), sort_keys=True), file=out, flush=True)
            print(workload, "file parity", flush=True)
        negative(root, bench, blood, workload)
        print("Rejected 11 snapshot faults in both engines")


if __name__ == "__main__":
    main()
