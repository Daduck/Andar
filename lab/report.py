"""Private, reproducible CSV views over v2 evidence. No ranking or promotion."""

import argparse
from collections import defaultdict
from contextlib import closing
import csv
import hashlib
import json
from pathlib import Path
from statistics import median, quantiles
import struct
import subprocess

from . import evidence as e, history, paired, public


def save(path, records):
    if not records:
        return
    with path.open("w", encoding="utf-8", newline="") as out:
        writer = csv.DictWriter(out, fieldnames=records[0])
        writer.writeheader()
        writer.writerows(records)


def first_touches(plan):
    """Warmup is a barrier. Each previously unseen key needs exactly one initial read."""
    cfg = plan["config"]
    size = 100000 if cfg["profile"] == "small" else 1000
    data = subprocess.check_output([e.BENCH, "__inputs", cfg["profile"], str(cfg["seeds"][0]),
                                    "study:" + cfg["workload"]], timeout=30)
    e.require(hashlib.sha256(data).hexdigest() == plan["jobs"][0]["inputs"], "workload")
    n = (len(data)-44)//24
    keys = [key for _, *key in struct.iter_unpack("<4I", data[44:44+16*n])]
    return len(set(map(tuple, keys))) - len(set(map(tuple, keys[:size//5])))


def spread(values):
    if not values or None in values:
        return [None] * 3
    q1, q3 = quantiles(values, method="inclusive")[::2] if len(values) > 1 else values * 2
    return [q1, median(values), q3]


def summarize(h):
    view = public.project(h, "local")
    first = first_touches(h.plan)
    raw = {(r["job"], r["attempt"]): r["payload"] for r in h.events if r["state"] == "accepted"}
    attempts, pairs, estimates, groups = [], [], [], defaultdict(list)
    for a in view["attempts"]:
        ident = dict(campaign=view["alias"], workload=h.config["workload"], seed=a["seed"],
                     depth=a["depth"], stage=a["stage"], reference=a["reference"], candidate=a["candidate"])
        attempt = dict(**ident, job=a["job"], attempt=a["attempt"], candidate_first=a["first"])
        attempts.append(dict(**attempt, state=a["state"], reason=a["reason"], seconds=a["seconds"]))
        if a["state"] != "accepted":
            continue
        members = raw[a["job"], a["attempt"]]["members"]
        values = {s["metric"]: (s["reference"], s["value"]) for s in a["scores"]}
        for role, m in members.items():
            summary = dict(rereads=m["all"]["file_reads"]-first,
                           A_misses=m["A"]["requests"]-m["A"]["cache_hits"],
                           B_misses=m["B"]["requests"]-m["B"]["cache_hits"])
            if "actual" in m.get("diagnosis", {}):
                for key in ("scan_admissions", "scan_resets"):
                    summary[key] = m["diagnosis"]["actual"][key]
            for metric, value in summary.items():
                values.setdefault(metric, [None, None])[int(role == "candidate")] = value
        for metric, (left, right) in values.items():
            left, right, delta = paired.contrast(metric, h.config["workload"], left, right)
            record = dict(**attempt, metric=metric, baseline=left, measured=right, delta=delta)
            pairs.append(record)
            groups[a["depth"], a["stage"], a["candidate"], metric].append(record)
    for (depth, stage, candidate, metric), rows in list(groups.items()):
        ref = rows[0]["reference"]
        noise = [r["delta"] for r in groups.get((depth, "noise", ref, metric), [])]
        stats = paired.statistics([r["delta"] for r in rows], noise)
        common = {k: rows[0][k] for k in ("campaign", "workload", "seed", "depth", "stage",
                                         "reference", "candidate")}
        for role in ("baseline", "measured"):
            for label, value in zip(("q1", "median", "q3"), spread([r[role] for r in rows])):
                common[role + "_" + label] = value
        estimates.append(dict(**common, metric=metric, **stats))
    return attempts, pairs, estimates


def report(root):
    serial = root / "serial.json"
    if serial.exists():
        rows = []
        for run in json.loads(serial.read_bytes())["results"]:
            for order, records in run["orders"].items():
                reference = next(r["source_bytes"] for r in records if r["policy"] == "lru")
                control = min((r for r in records if r["policy"] in ("lru", "clock")),
                              key=lambda row: (row["source_bytes"], row["policy"] != "lru"))
                for record in records:
                    rows.append(dict(workload=run["workload"], seed=run["seed"], kib=run["kib"],
                                     observation=run["observation"], order=order, **record,
                                     lru_delta=e.improvement(reference, record["source_bytes"]),
                                     control=control["policy"], control_bytes=control["source_bytes"],
                                     delta=e.improvement(control["source_bytes"], record["source_bytes"])))
        save(root / "serial.csv", rows)
    if not (root / "history.sqlite").exists():
        return
    attempts, pairs, estimates = [], [], []
    with closing(history.connect(root)) as db:
        db.execute("BEGIN")
        for (name,) in db.execute("SELECT campaign FROM events WHERE state='created' ORDER BY seq"):
            h = history.History(db, name)
            if h.config["version"] != 2:
                continue
            a, p, s = summarize(h)
            attempts.extend(a)
            pairs.extend(p)
            estimates.extend(s)
    for label, rows in (("attempts", attempts), ("pairs", pairs), ("estimates", estimates)):
        save(root / (label + ".csv"), rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, default=Path("runs/study"))
    report(cli.parse_args().root)
