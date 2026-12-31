"""Replay a known single writer's closed exports. Never inspect a live cluster."""
import argparse
from pathlib import Path
import re
import tempfile

from . import evidence as e, frozen, isolated, pressure, shadow, shadow_faults, slot

STAGES = ("initial", "update", "restore", "rewrite", "empty", "refill")


def inspect(files):
    e.require(set(files) == {"manifest", *(stage+".bin" for stage in STAGES)}, "snapshot files")
    paths, images = [], []
    for line, stage in zip(files["manifest"].decode("ascii").splitlines(), STAGES, strict=True):
        name, path, size, rows, total, digest = line.split("|")
        data = files[stage+".bin"]
        expected = (0, 0, 0) if stage == "empty" else (8192, 100, 35350+int(stage == "update"))
        e.require(name == stage and re.fullmatch(r"base/\d+/\d+", path)
                  and (int(size), int(rows), int(total)) == expected, "snapshot metadata")
        e.require(len(data) == int(size) and frozen.sha(data) == digest, "snapshot bytes")
        paths.append(path)
        images.append(data)
    e.require(paths[0] == paths[1] == paths[2] and len(set(images[:3])) == 3, "update and restore")
    e.require(paths[3] not in paths[:3] and paths[4] not in paths[:4] and paths[5] == paths[4]
              and len({path.rsplit("/", 1)[0] for path in paths}) == 1, "rewrite and reuse")
    return images


def replay(root):
    output = root/"output"
    e.require(output.stat().st_size <= 1024**2 and pressure.read(root/"receipt.json") ==
              dict(sha256=e.file_hash([output])), "publication receipt")
    images = inspect(frozen.unpack(output))
    # Content identity is deliberately restored on the last switch. The epoch is not.
    ids = [int(frozen.sha(data)[:16], 16) if data else None for data in images]
    publications = list(enumerate(ids+[ids[0]]))
    results = {}
    with tempfile.TemporaryDirectory() as tmp:
        for i, stage in enumerate(STAGES):
            if ids[i] is None:
                results[stage] = "empty"
                continue
            folder = Path(tmp)/stage
            folder.mkdir()
            (folder/"pages.bin").write_bytes(images[i])
            (folder/"observed.txt").write_bytes(b"0\n")
            frozen.oracle(folder, dict(generation=ids[i], pages=1, observations=1), "pack")
            with shadow.responder(folder, ids[i], 1) as (writer, reader):
                before = (ids[i], i)
                dispositions = []
                for seq, target in enumerate([i, i+1]+([len(ids)] if i == 0 else []), 1):
                    request = shadow.submit(writer, seq, ids[i], 0, 1)
                    epoch, identity = publications[target]
                    result = shadow_faults.compare(reader, request, before,
                                                   lambda: (identity, epoch), images[i])
                    e.require(result == ("matched" if target == i else "changed"), "publication")
                    dispositions.append(result)
                results[stage] = dispositions
    return results


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--capture", action="store_true")
    args = cli.parse_args()
    with slot.exclusive():
        if args.capture:
            isolated.prepare(args.root)
            isolated.execute(args.root, 512, 120, (pressure.SQL/"publication.sh").read_text(), b"")
            pressure.save(args.root/"receipt.json", dict(sha256=e.file_hash([args.root/"output"])))
        print(e.encode(replay(args.root)))
