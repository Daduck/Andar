"""Larger shared-buffer controls, with evicted and fully resident scans."""
import argparse
from pathlib import Path

from . import evidence as e, isolated, pressure, slot, switch_probe, visibility, wait_trace

BUDGETS = (16, 32, 64, 128, 256, 1024)
ORDER = [f"{mb}-{width}{mode}" for mb in BUDGETS for width in (24, 128) for mode in "pnh"]
STOCK = "793ca5d2f492672ceb7fc00141ab87a2797eab02e32172893d054938a093b55f"
PACKET = "037148cc0b574f6fce34933bc88cd842e9f5e7f7869a25e84958b615846f8f27"


def resident(doc):
    plan = doc[0]["Plan"]
    node, = plan["Plans"]
    e.require(plan["Node Type"] == "Aggregate" and plan["Actual Rows"] == 1
              and node["Node Type"] == "Seq Scan" and node["Relation Name"] == "fixture"
              and node["Actual Rows"] == 1000000 and node["Actual Loops"] == 1
              and node["Shared Read Blocks"] == 0 and node["Shared Hit Blocks"] == 4425
              and "Execution Time" not in doc[0], "resident scan")


def reconcile(members):
    for key in ORDER[::3]:
        stock, normal, held = (members[key[:-1]+m] for m in "pnh")
        e.require(len(stock) == len(normal) == len(held) == 8, "memory scan count")
        for a, b, c in zip(stock, normal, held):
            e.require((a["count"], a["capacity"]) == (b["count"], b["capacity"])
                      == (c["count"], c["capacity"]) and b["largest"] > 1 and c["largest"] > 1,
                      "memory request mismatch")


def replay(raw):
    docs = iter(visibility.documents(raw))
    result = []
    for order in (ORDER, ORDER[::-1]):
        members = {}
        for label in order:
            mb, name = label.split("-")
            width, mode = int(name[:-1]), name[-1]
            size = "1GB" if mb == "1024" else mb+"MB"
            e.require(next(docs) == [name, "190000", size, "1", "off", "0", "worker",
                                     f"{width}kB", "100"], "memory settings")
            rows = [switch_probe.scan(next(docs), mode, width, i == 0, pins=True) for i in range(9)]
            if int(mb) >= 64:
                e.require(next(docs) == 4425, "prewarm")
                resident(next(docs))
            e.require(next(docs) == 3500003500000, "memory answer")
            members[label] = rows[1:]
        reconcile(members)
        result.append(members)
    e.require(not list(docs), "extra memory scans")
    return result


def study(root, archive=None):
    if archive:
        packet = archive.read_bytes()
        e.require(wait_trace.packet_info(packet)["packet"] == PACKET, "unexpected packet")
        build = isolated.prepare(root)
        e.require(wait_trace.calibrate(root/"cal", archive)["build"] == build, "calibration build")
        program = switch_probe.cold_script(ORDER, 8, prewarm=True)
        isolated.execute(root, 2048, 900, program, packet)
    cal = wait_trace.calibrate(root/"cal")
    e.require(cal["binary"]["packet"] == PACKET and cal["build"] == pressure.read(root/"build.json")
              and (root/"output").stat().st_size <= 64*1024**2, "memory capture")
    return dict(control=e.digest(cal), orders=replay((root/"output").read_bytes()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--run", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.run)))
