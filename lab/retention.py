"""Measure retained heap page profiles under repeated, untimed prepared SELECTs."""
import argparse
from pathlib import Path

from . import evidence as e, frozen, isolated, memory_probe, memory_trials
from . import observer, pressure, slot, switch_probe, visibility

BUDGETS = (16, 128, 256)
ORDER = [(mb, w) for mb in BUDGETS for w in memory_trials.WIDTHS]


def profile(samples, *, large=False):
    answer, heap = memory_trials.fixture(large)
    e.require(len(samples) == 65 and samples[1::2] == [answer]*32,
              "retained answers")
    counters = samples[::2]
    e.require(all(len(s) == 2 and all(type(n) is int and n >= 0 for n in s)
                  for s in counters), "relation counters")
    reads = []
    for (a, b), (x, y) in zip(counters, counters[1:]):
        e.require(x >= a and y >= b and x-a+y-b == heap, "retained coverage")
        reads.append(x-a)
    return reads


def study(root, archive=None, *, large=False):
    budgets = memory_trials.LARGE if large else BUDGETS
    order = [(mb, 128) for mb in budgets] if large else ORDER
    answer, _ = memory_trials.fixture(large)
    if archive:
        packet = archive.read_bytes()
        e.require(frozen.sha(packet) == memory_probe.PACKET, "packet")
        isolated.prepare(root)
        mask = " split" if large else ""
        cmds = [f"member {i} smoke {mb} {w} p 0 0{mask}"
                for i, (mb, w) in enumerate(order+order[::-1])]
        script = "profile=stream\nprobe=1\n" + memory_trials.program(cmds)
        if large:
            script = "fixture_rows=2000000\n"+script
        isolated.execute(root, 2048, 900, script, packet)
        pressure.save(root/"receipt.json", dict(sha256=frozen.sha((root/"output").read_bytes())))
    files = observer.files(root)
    e.require(files.pop("builds").decode().splitlines()[0] ==
              memory_probe.STOCK+"  local/bin/postgres", "stock")
    results = {str(mb): [] for mb in budgets}
    for i, (mb, width) in enumerate(order+order[::-1]):
        docs = list(visibility.documents(files.pop(f"{i}.sql")))
        e.require(docs[0] == ["190000", f"{mb}MB", "100", "1", "off", "0", "worker",
                              f"{width}kB"] and docs[-1] == answer, "retained settings")
        warm = switch_probe.scan(docs[1], "p", width, False, pins=True, large=large)
        results[str(mb)].append(dict(width=width, warm=warm, reads=profile(docs[2:-1], large=large)))
    e.require(not files, "extra measurements")
    stable = [int(mb) for mb, rows in results.items() if len({tuple(x["reads"]) for x in rows}) == 1]
    return dict(build=pressure.read(root/"build.json"), stable=stable, profiles=results)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--run", type=Path)
    cli.add_argument("--large", action="store_true")
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.run, large=args.large)))
