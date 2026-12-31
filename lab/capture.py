"""7b.1 binary correctness only. No timing or PostgreSQL service endpoint."""
import argparse
import io
from pathlib import Path
import tarfile

from . import evidence as e, frozen, isolated, observer, pressure, quiet, slot


def inspect_packet(packet, prior, *, mapped=False):
    with tarfile.open(fileobj=io.BytesIO(packet), mode="r:") as archive:
        files = archive.getnames()
        paths = ["local/bin/postgres", "local/bin/observed"]
        if mapped:
            paths.append("local/bin/mark")
        for name in ("capture", "builds", *paths):
            e.require(files.count(name) == 1 and archive.getmember(name).isreg(), "build entry")
        e.require(archive.extractfile("capture").read() == (b"A2\n" if mapped else b"A1\n"), "binary tag")
        lines = archive.extractfile("builds").read().decode("ascii").splitlines()
        expected = [frozen.sha(archive.extractfile(path).read())+"  "+path
                    for path in paths]
        e.require(lines == expected and lines[0] == prior["builds"][0]
                  and lines[1][:64] not in {line[:64] for line in prior["builds"]}, "binary builds")
    return dict(packet=frozen.sha(packet), builds=lines)


def study(root, reference, archive=None):
    original = quiet.reference(reference)
    if archive is not None:
        packet = archive.read_bytes()
        candidate = inspect_packet(packet, original)
        build = isolated.prepare(root)
        e.require(build["image"] == pressure.read(reference/"build.json")["image"], "image changed")
        pressure.save(root/"request.json", dict(original=original, candidate=candidate, build=build))
        for method, width in observer.CELLS:
            observer.launch(root/f"{method}-{width}", method, width, True, packet, binary=True)
    request = pressure.read(root/"request.json")
    build = pressure.read(root/"build.json")
    e.require(build["image"] == pressure.IMAGE == pressure.read(reference/"build.json")["image"]
              and request["build"] == build and request["original"] == original, "reference identity")
    rows = []
    for method, width in observer.CELLS:
        row = observer.evaluate(root/f"{method}-{width}", method, width, smoke=True, binary=True)
        e.require(row["builds"] == request["candidate"]["builds"]
                  and row["builds"][0] == original["builds"][0]
                  and row["builds"][1] != original["builds"][1], "capture identity")
        rows.append(row)
    e.require(len({r["generation"] for r in rows}) == 4, "repeated generation")
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("reference", type=Path, help="reviewed text observer journal")
    cli.add_argument("--run", type=Path, help="reviewed local binary build archive")
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.reference, args.run)))
