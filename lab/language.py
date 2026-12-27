"""Offline local 4g pairs. No worker credentials, evaluator calls or foreign code."""
from collections import defaultdict
import json
import math
import re

from . import evidence as e, paired, replica

METRICS = ("requests_per_second", "A_p50_ns", "A_p95_ns", "A_p99_ns", "B_p99_ns",
           "scan_seconds", "cpu_seconds", "peak_rss_bytes", "file_bytes", "cache_hits")
STAGES = (("rust", "rust"), ("blood", "blood"), ("rust", "blood"))


def source_group(digest):
    # The two original 76f43f0 checkouts had identical Git trees but
    # different working-tree newlines. Preserve their original bindings.
    if digest == "c8430e1f08d3361011344bd4f8dd5e3d55b53166a6adcf4ecb037b810cad24e0":
        return "0c6cfbff39af1a0fe951851525d54f80d01ef49c5f8e7fa0425b6def51f6af61"
    return digest


def cells(stage):
    if stage == "diagnostic":
        return [("mixed", 4)]
    if stage == "development":
        return [(name, d) for name in replica.PRIMARY for d in (1, 16)]
    e.require(stage == "confirmation")
    return [(name, d) for name in ("mixed", "repeat") for d in (1, 16)]


def schedule():
    for stage, engines in enumerate(STAGES):
        for pair in range(5):
            for side in ((1, 0) if pair % 2 else (0, 1)):
                yield stage, pair, side, engines[side]


def summarize(rows, workload, depth):
    e.require(len(rows) == 30)
    series = defaultdict(dict)
    for row, key in zip(rows, schedule(), strict=True):
        stage, pair, side, engine = key
        e.require((row["stage"], row["pair"], row["side"], row["engine"]) == key, "order")
        values = row["values"]
        e.require(set(values) == set(METRICS))
        e.require(all((v is None and k == "scan_seconds") or
                      (type(v) in (float, int) and math.isfinite(v) and v >= 0)
                      for k, v in values.items()), "metric")
        e.require(type(row["slots"]) is int and type(row["bytes"]) is int, "allocation")
        e.require(0 < values["A_p50_ns"] <= values["A_p95_ns"] <= values["A_p99_ns"])
        e.require(values["file_bytes"] % 8200 == 0)
        e.require(0 < values["peak_rss_bytes"] <= 2 << 30 and values["requests_per_second"] > 0)
        e.require(0 < row["slots"]*8192 < row["bytes"] <= 32 << 20)
        e.require((values["scan_seconds"] is None) == (workload in ("alone", "uniform")))
        series[stage, pair, side] = values
    e.require(len({r["slots"] for r in rows}) == 1, "unequal slots")
    for engine in ("rust", "blood"):
        e.require(len({r["bytes"] for r in rows if r["engine"] == engine}) == 1)
    if depth == 1:
        for metric in ("file_bytes", "cache_hits"):
            e.require(len({r["values"][metric] for r in rows}) == 1, "serial count drift")
    scores = {}
    for metric in METRICS:
        groups = [[e.improvement(series[k, i, 0][metric], series[k, i, 1][metric],
                                 metric in ("requests_per_second", "cache_hits"))
                   for i in range(5)] for k in range(3)]
        exact = depth == 1 and metric in ("file_bytes", "cache_hits")
        rust, blood = (paired.statistics(groups[2], noise, exact) for noise in groups[:2])
        if rust["tolerance"] is None or blood["tolerance"] is None:
            result = paired.statistics(groups[2], [])
        else:
            result = max((rust, blood), key=lambda s: s["tolerance"])
        scores[metric] = result
    return dict(workload=workload, depth=depth, slots=rows[0]["slots"], scores=scores,
                cache_bytes=[rows[i]["bytes"] for i in (0, 10)],
                scan_ok=all((r["values"]["scan_seconds"] or 0) <= 10 for r in rows))


def project(db):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='native'").fetchone():
        return None
    meta = json.loads(db.execute("SELECT data FROM native WHERE seq=0").fetchone()[0])
    expected = cells(meta["study"])
    for key in ("rust", "blood"):
        e.require(re.fullmatch(r"\d{1,3}\.\d{1,3}\.\d{1,3}", meta[key]), "compiler")
    e.require(meta["blood"] == "0.0.25")
    for key in ("bench", "oracle", "candidate", "implementation", "host"):
        e.require(re.fullmatch(r"[a-f0-9]{64}", meta[key]), "digest")
    e.require(type(meta["budget"]) is int and 0 < meta["budget"] <= 4800)
    e.require(type(meta["start"]) in (int, float) and 0 < meta["start"] < 1e10)
    entries, pending = [], []
    previous = meta["start"]
    for seq, payload in db.execute("SELECT seq,data FROM native WHERE seq>0 ORDER BY seq"):
        e.require(len(entries) < len(expected) and seq == len(entries)*30 + len(pending)+1)
        name, depth = expected[len(entries)]
        row = json.loads(payload)
        e.require((row["workload"], row["depth"]) == (name, depth) and row["binding"] == e.digest(meta))
        e.require(type(row["utc"]) in (int, float) and previous <= row["utc"] < 1e10)
        e.require(row["utc"] <= meta["start"] + meta["budget"], "expired")
        e.require(re.fullmatch(r"[a-f0-9]{64}", row["member"]), "member")
        previous = row["utc"]
        pre = row["preflight"]
        e.require(pre["policy"] == "weigh-3" and pre["slots"] == row["slots"] and
                  (pre["workload"], pre["depth"]) == (name, depth) and
                  (not pending or pending[0]["preflight"] == pre), "preflight")
        for key in ("input_sha256", "order_sha256"):
            e.require(re.fullmatch(r"[a-f0-9]{64}", pre[key]), "preflight digest")
        e.require((1 if depth == 1 else 2) <= pre["overlap"] <= depth)
        if row["engine"] == "blood":
            e.require(row["bytes"] == pre["cache_bytes"] and
                      (1 if depth == 1 else 2) <= row["overlap"] <= depth)
        pending.append(row)
        if len(pending) == 30:
            result = summarize(pending, name, depth)
            entries.append(dict(result, at=row["utc"]))
            pending.clear()
    return dict(study=meta["study"], rust=meta["rust"], blood=meta["blood"],
                completed=entries, pending=len(pending), total=len(expected))
