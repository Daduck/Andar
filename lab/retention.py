"""Measure retained heap page profiles under repeated, untimed prepared SELECTs."""
import argparse
from pathlib import Path

from . import evidence as e, frozen, isolated, memory_probe, memory_trials
from . import observer, pressure, slot, switch_probe, visibility

BUDGETS = (16, 128, 256)
ORDER = [(mb, w) for mb in BUDGETS for w in memory_trials.WIDTHS]


def profile(samples):
    e.require(len(samples) == 65 and samples[1::2] == [memory_trials.ANSWER]*32,
              "retained answers")
    counters = samples[::2]
    e.require(all(len(s) == 2 and all(type(n) is int and n >= 0 for n in s)
                  for s in counters), "relation counters")
    reads = []
    for (a, b), (x, y) in zip(counters, counters[1:]):
        e.require(x >= a and y >= b and x-a+y-b == 4425, "retained coverage")
        reads.append(x-a)
    return reads


def study(root, archive=None):
    if archive:
        packet = archive.read_bytes()
        e.require(frozen.sha(packet) == memory_probe.PACKET, "packet")
        isolated.prepare(root)
        cmds = [f"member {i} smoke {mb} {w} p 0 0"
                for i, (mb, w) in enumerate(ORDER+ORDER[::-1])]
        script = "profile=stream\nprobe=1\n" + memory_trials.program(cmds)
        isolated.execute(root, 2048, 900, script, packet)
        pressure.save(root/"receipt.json", dict(sha256=frozen.sha((root/"output").read_bytes())))
    files = observer.files(root)
    e.require(files.pop("builds").decode().splitlines()[0] ==
              memory_probe.STOCK+"  local/bin/postgres", "stock")
    results = {str(mb): [] for mb in BUDGETS}
    for i, (mb, width) in enumerate(ORDER+ORDER[::-1]):
        docs = list(visibility.documents(files.pop(f"{i}.sql")))
        e.require(docs[0] == ["190000", f"{mb}MB", "100", "1", "off", "0", "worker",
                              f"{width}kB"] and docs[-1] == memory_trials.ANSWER, "retained settings")
        warm = switch_probe.scan(docs[1], "p", width, False, pins=True)
        results[str(mb)].append(dict(width=width, warm=warm, reads=profile(docs[2:-1])))
    e.require(not files, "extra measurements")
    stable = [int(mb) for mb, rows in results.items() if len({tuple(x["reads"]) for x in rows}) == 1]
    return dict(build=pressure.read(root/"build.json"), stable=stable, profiles=results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--run", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.run)))
