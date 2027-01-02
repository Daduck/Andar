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


def vm_point(line):
    base, read, written = line.rsplit(" ", 2)
    e.require((read == written == "-1") or all(re.fullmatch(r"[0-9]{1,18}", x)
              for x in (read, written)), "VM counter pair")
    return dict(point(base), read=int(read), written=int(written))


def observed(host, raw, minutes, unit="sync-8"):
    """Match the external counters to each unmodified synchronous receipt."""
    from . import activity
    from fractions import Fraction
    info = activity.diagnose_bytes(host, cost=True, unit=unit)
    e.require(info["state"] not in ("empty", "incomplete", "unknown", "probe")
              and raw.endswith(b"\n") and len(raw) <= 4*1024**2, "missing load record")
    lines = raw.decode("ascii").replace("\r\n", "\n").split("\n")[:-1]
    pos = 0
    previous = None
    samples = []
    reasons = set()
    for line in host.decode("ascii").splitlines():
        key = line.split()[0]
        state, count, gap, _, cpu = activity.sample(line, key)
        e.require(pos < len(lines) and lines[pos] == line and pos+count+2 <= len(lines),
                  "wrong receipt or sample count")
        points = [vm_point(s) for s in lines[pos+1:pos+count+2]]
        pos += count+2
        first, last = points[0], points[-1]
        if key.endswith(":open"):
            samples.append(first)
        else:
            e.require(first == previous, "lost boundary")
        previous = last
        samples.extend(points[1:])
        ticks = last["total"]-first["total"]
        busy = ticks-(last["free"]-first["free"])
        e.require(0 <= busy <= ticks and cpu == (round(Fraction(100*busy, ticks)) if ticks else 0),
                  "load differs from receipt")
        for p in points:
            reasons.update(p["kinds"])
            if p["idle"] < minutes*60:
                reasons.add("activity")
            if p["memory"] < 3072:
                reasons.add("memory")
        if gap > 500:
            reasons.add("gap")
        if key.endswith(":end") and (not ticks or cpu > 40):
            reasons.add("cpu")
        e.require((not reasons and state == "clear") or
                  ("gap" in reasons and state == "gap") or
                  ("activity" in reasons and state == "active") or
                  (reasons-{"activity", "gap"} and state == "busy"), "unexplained admission")
    e.require(pos == len(lines), "extra observations")
    for a, b in zip(samples, samples[1:]):
        e.require(all(b[k] >= a[k] for k in ("ms", "total", "free", "cpu")), "counter reversal")
    known = [p for p in samples if p["read"] >= 0]
    e.require(all(a["read"] <= b["read"] and a["written"] <= b["written"]
                  for a, b in zip(known, known[1:])), "VM counter reset")
    io = None
    if len(known) == len(samples):
        io = {k:known[-1][k]-known[0][k] for k in ("read", "written")}
    return dict(vm_logical_bytes=io, refused=sorted(reasons), samples=len(samples), starts=sum(p["starts"] for p in samples),
                exits=sum(p["exits"] for p in samples), available_mib=min(p["memory"] for p in samples),
                observer_cpu_us=samples[-1]["cpu"]-samples[0]["cpu"],
                elapsed_ms=samples[-1]["ms"]-samples[0]["ms"],
                disk_peak_Bps=max((p["disk"] for p in samples if p["disk"] >= 0), default=None),
                disk_unknown=sum(p["disk"] < 0 for p in samples), sha256=hashlib.sha256(raw).hexdigest())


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
