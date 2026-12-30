"""7b.1 stock control. Offline by default. Never run the candidate here."""
import argparse
from pathlib import Path
import re
import tempfile

from . import evidence as e, frozen, isolated, observer, observer_events as ev, pressure, slot


def reference(root):
    """Use the exact original, operator-reviewed archive and server pair."""
    packet = pressure.read(root/"payload.json")["sha256"]
    builds = {observer.files(root/f"{method}-{width}")["builds"]
              for method, width in observer.CELLS}
    e.require(len(builds) == 1, "inconsistent reference builds")
    lines = builds.pop().decode("ascii").splitlines()
    e.require(len(lines) == 2 and lines[0][:64] != lines[1][:64] and
              all(re.fullmatch(r"[a-f0-9]{64}  local/bin/"+name, line)
                  for name, line in zip(("postgres", "observed"), lines)), "reference pair")
    return dict(packet=packet, builds=lines)


def member(files, label, method, width):
    settings = f"190000|2MB|16|off|0|{method}|{width}kB\n".encode()
    e.require(files.pop(label+".settings") == settings, "stock settings")
    groups = ev.parse(files.pop(label+".events"), {}, width//8)
    steps = ["prepare", *[f"pass{i}" for i in range(65)], "answer"]
    e.require(list(groups) == steps and not any(groups.values()), "stock steps")
    scans, total = ev.explain(files.pop(label+".sql"), "scan")
    e.require(total == 8750175000 and len(scans) == 65, "scan count or answer")
    for reads, hits, us in scans:
        e.require(type(reads) is type(hits) is int and min(reads, hits) >= 0
                  and reads+hits == 222 and us > 0, "scan accounting")
    reads, hits, us = map(sum, zip(*scans[1:]))
    return dict(us=us, reads=reads, hits=hits)


def comparison(left, right):
    matched = all(left[k] == right[k] for k in ("reads", "hits"))
    noise = 100*abs(right["us"]-left["us"])/left["us"]
    return dict(members=[left, right], noise=noise, matched=matched,
                stable=matched and noise <= 5)


def cell(path, method, width, builds):
    files = observer.files(path)
    e.require(files.pop("cell") == f"{method} {width} 0\n".encode() and
              files.pop("builds").decode().splitlines() == builds and
              not files.pop("setup.events"), "unexpected control")
    with tempfile.TemporaryDirectory() as tmp:
        archive = Path(tmp)/"export.tar"
        archive.write_bytes(files.pop("export.tar"))
        report, _, _ = frozen.inspect(frozen.unpack(archive), method)
    e.require(report["heap"] == 222, "heap size")
    pairs = [comparison(member(files, f"time-{i}-0", method, width),
                        member(files, f"time-{i}-1", method, width)) for i in range(3)]
    e.require(not files, "extra stock record")
    return dict(method=method, width=width, generation=report["generation"], pairs=pairs)


def study(root, prior, archive=None):
    original = reference(prior)
    if archive is not None:
        packet = archive.read_bytes()
        e.require(frozen.sha(packet) == original["packet"], "changed build archive")
        build = isolated.prepare(root)
        e.require(build["image"] == pressure.read(prior/"build.json")["image"], "image changed")
        pressure.save(root/"request.json", dict(original, build=build))
        for method, width in observer.CELLS:
            observer.launch(root/f"{method}-{width}", method, width, False, packet, stock_only=True)
    build = pressure.read(root/"build.json")
    e.require(build["image"] == pressure.IMAGE == pressure.read(prior/"build.json")["image"]
              and pressure.read(root/"request.json") == dict(original, build=build), "control identity")
    cells = [cell(root/f"{m}-{w}", m, w, original["builds"]) for m, w in observer.CELLS]
    e.require(len({c["generation"] for c in cells}) == 4, "repeated fixture")
    return dict(cells=cells, stable=all(p["stable"] for c in cells for p in c["pairs"]))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("prior", type=Path, help="reviewed original 7b journal")
    cli.add_argument("--run", type=Path, help="original reviewed 7b build archive")
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.prior, args.run)))
