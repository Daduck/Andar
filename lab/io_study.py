"""Run and audit the registered Linux-only 5c guest accounting experiment."""
import argparse
import hashlib
import io
import json
from pathlib import Path
from statistics import quantiles
import tarfile

from . import evidence as e, isolated, pressure, slot

MIB = 1 << 20
CAPS = (48, 160)
PROGRAM = """
tar xf -
./io_probe measure
sha256sum fixture
cat "$cg/memory.events"
cat "$cg/memory.peak"
"""


def packet(folder):
    stream = io.BytesIO()
    with tarfile.open(fileobj=stream, mode="w") as tar:
        for name in ("io_probe", "geometry"):
            data = (folder/name).read_bytes()
            info = tarfile.TarInfo(name)
            info.size, info.mode = len(data), 0o700
            tar.addfile(info, io.BytesIO(data))
    return stream.getvalue()


def difference(row, counter):
    start, stop = row["before"][counter], row["after"][counter]
    if start is None or stop is None:
        return None
    e.require(0 <= start <= stop, "counter reversal")
    return stop-start


def compare(rows, counter, narrow=False):
    values = [difference(row, counter) for row in rows]
    if None in values or len(values) != 12:
        return dict(values=values, verdict="unavailable")
    noise = abs(values[0]-values[1])
    pairs = [sorted(zip(rows[i:i+2], values[i:i+2]),
                    key=lambda r: r[0]["requested"] == 68*MIB if narrow else r[0]["direct"])
             for i in range(2, 12, 2)]
    deltas = [a-b for ((_, a), (_, b)) in pairs]
    changes = [100*d/a if a else None for d, ((_, a), _) in zip(deltas, pairs)]
    low, med, high = quantiles(deltas, n=4, method="inclusive")
    verdict = "inconclusive"
    if any(b < 64*MIB for _, (_, b) in pairs) or narrow and min(values) < 64*MIB:
        verdict = "review direct"
    elif narrow:
        if med > noise and quantiles(changes, n=4, method="inclusive")[0] > 0 and sorted(changes)[2] >= 20:
            verdict = "512 bytes"
    elif abs(med) > noise and (low > 0 or high < 0):
        verdict = "direct" if med > 0 else "buffered"
    return dict(values=values, noise=noise, deltas=deltas, changes=changes,
                band=[low, med, high], verdict=verdict)


def review(raw, narrow=False):
    lines = raw.decode("ascii").splitlines()
    geometry = json.loads(lines.pop(0))
    direct = geometry["direct"]
    if narrow:
        e.require(direct and (geometry["memory"], geometry["offset"]) == ("4", "512"), "width")
    if direct:
        e.require(all(0 < int(geometry[k]) <= 4096 and 4096 % int(geometry[k]) == 0
                      for k in ("memory", "offset")), "unsupported geometry")
    cells = []
    for depth in (1, 16):
        for stride in (1, 4051):
            rows = []
            first = 59100 if narrow else 59000
            for seed in range(first, first+(6 if direct else 1)):
                for side in range(2):
                    candidate = seed != first and side == seed % 2
                    requested = 68*MIB if narrow and candidate else 96*MIB
                    row = json.loads(lines.pop(0))
                    e.require((row["depth"], row["stride"], row["seed"], row["direct"], row["requested"])
                              == (depth, stride, seed, narrow or candidate, requested),
                              "unexpected pass")
                    rows.append(row)
            proc, cg = (compare(rows, i, narrow) for i in range(2))
            verdict = proc["verdict"] if proc["verdict"] == cg["verdict"] else "inconclusive"
            cells.append(dict(depth=depth, stride=stride, process=proc, guest=cg, verdict=verdict))
    digest, filename = lines.pop(0).split()
    e.require(filename == "fixture" and len(bytes.fromhex(digest)) == 32, "fixture")
    peak = int(lines.pop())
    events = {k: int(v) for k, v in (line.split() for line in lines)}
    e.require(events["oom"] == events["oom_kill"] == 0, "OOM")
    return dict(geometry=geometry, cells=cells, digest=digest, peak=peak, events=events)


def verify(root, narrow=False):
    observations = []
    for cap in ((160,) if narrow else CAPS):
        folder = root/str(cap)
        raw = (folder/"output").read_bytes()
        e.require(hashlib.sha256(raw).hexdigest() == pressure.read(folder/"receipt.json")["sha256"],
                  "changed receipt")
        observations.append(dict(cap=cap, **review(raw, narrow)))
    e.require(len({r["digest"] for r in observations}) == 1, "different snapshots")
    return observations


def run(root, folder, narrow=False):
    with slot.exclusive():
        isolated.prepare(root)
        payload = packet(folder)
        pressure.save(root/"payload.json", dict(sha256=hashlib.sha256(payload).hexdigest()))
        for cap in ((160,) if narrow else CAPS):
            path = root/str(cap)
            path.mkdir()
            program = PROGRAM.replace("probe measure", "probe width") if narrow else PROGRAM
            isolated.execute(path, cap, 900, program, payload)
            raw = (path/"output").read_bytes()
            e.require(len(raw) < 16*MIB, "evidence budget")
            review(raw, narrow)
            pressure.save(path/"receipt.json", dict(sha256=hashlib.sha256(raw).hexdigest()))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--width", action="store_true", help="separate 512-byte follow-up")
    parser.add_argument("--run", type=Path, help="directory with the two reviewed Linux binaries")
    args = parser.parse_args()
    if args.run:
        run(args.root, args.run, args.width)
    print(e.encode(verify(args.root, args.width)))
