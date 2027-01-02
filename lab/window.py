"""Recount a Windows observation window. This command never launches a job."""
import argparse
import hashlib
from pathlib import Path
import re

from . import evidence as e


CATEGORIES = {"runner", "andar", "build", "install", "media", "python", "vm"}


def point(line):
    fields = line.split(" ")
    e.require(len(fields) == 11 and all(re.fullmatch(r"[0-9]{1,18}", x)
              or i == 5 and x == "-1" for i, x in enumerate(fields[:-1])), "host counters")
    idle, ms, free, total, memory, disk, starts, exits, cpu, cost = map(int, fields[:-1])
    kinds = [] if fields[-1] == "-" else fields[-1].split(",")
    e.require(kinds == sorted(set(kinds)) and set(kinds) <= CATEGORIES
              and idle <= 2147483 and free <= total and total > 0, "host sample")
    return dict(idle=idle, ms=ms, free=free, total=total, memory=memory,
                disk=disk, starts=starts, exits=exits, cpu=cpu, cost=cost, kinds=kinds)


def audit(raw, minutes, probe=False):
    e.require(len(raw) <= 4*1024**2 and raw.endswith(b"\n"), "journal size or truncation")
    header, *lines = raw.decode("ascii").replace("\r\n", "\n").split("\n")[:-1]
    duration = 6000 if probe else 600000
    e.require(header == f"window-v1 {duration} {minutes}" and lines
              and type(minutes) is int and 1 <= minutes <= 1440, "window identity")
    rows = [point(line) for line in lines]
    first = block = prev = rows[0]
    peak = gap = 0
    reasons = []
    for i, row in enumerate(rows):
        if row["idle"] < minutes*60:
            reasons.append("activity")
        reasons.extend(row["kinds"])
        if row["memory"] < 11776:
            reasons.append("memory")
        delta = row["ms"]-prev["ms"]
        e.require(not i or (delta > 0 and row["cpu"] >= prev["cpu"]
                            and row["free"] >= prev["free"] and row["total"] >= prev["total"]),
                  "counter order")
        gap = max(gap, delta)
        if gap > 500:
            reasons.append("gap")
        elapsed = row["ms"]-first["ms"]
        if elapsed >= duration or (row["ms"]-block["ms"] >= 5000 and duration-elapsed >= 5000):
            ticks = row["total"]-block["total"]
            busy = ticks-(row["free"]-block["free"])
            e.require(0 <= busy <= ticks and ticks > 0, "CPU accounting")
            peak = max(peak, 100*busy/ticks)
            if 4*busy >= ticks:
                reasons.append("cpu")
            block = row
        if elapsed >= duration and row["cpu"] > 250*elapsed:
            reasons.append("observer")
        if reasons or elapsed >= duration:
            e.require(i == len(rows)-1, "continued after stop")
            break
        prev = row
    e.require(reasons or elapsed >= duration, "incomplete window")
    return dict(probe=probe, passed=not reasons, refused=reasons, samples=len(rows),
                elapsed_ms=elapsed, max_gap_ms=gap, peak_cpu_pct=round(peak, 3),
                observer_cpu_us=row["cpu"], max_sample_us=max(p["cost"] for p in rows),
                available_mib=min(p["memory"] for p in rows),
                disk_peak_Bps=max((p["disk"] for p in rows if p["disk"] >= 0), default=None),
                disk_unknown=sum(p["disk"] < 0 for p in rows),
                starts=sum(p["starts"] for p in rows), exits=sum(p["exits"] for p in rows),
                sha256=hashlib.sha256(raw).hexdigest())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("journal", type=Path)
    cli.add_argument("--idle-minutes", required=True, type=int)
    cli.add_argument("--probe", action="store_true")
    args = cli.parse_args()
    with args.journal.open("rb") as stream:
        result = audit(stream.read(4*1024**2+1), args.idle_minutes, args.probe)
    print(e.encode(result))
    if not result["passed"]:
        raise SystemExit(2)
