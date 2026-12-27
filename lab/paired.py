"""Closed-loop mixed file trials. A job owns both measurements or neither."""

import json
import math
from statistics import median, quantiles

from . import evidence as e

POLICIES = ("lru", "clock", "direct", "scan-resistant")
STUDY = (*POLICIES, "window-32", "resident-2q")
WORKLOADS = ("mixed", "order-4", "order-16", "order-64", "shuffle", "repeat", "alternate",
             "shift-during", "shift-after", "recurring", "uniform", "alone")
MEASURES = {
    "file_bytes": ("all", "file_bytes"), "A_p99_ns": ("A", "p99_ns"),
    "A_requests_per_second": ("A", "requests_per_second"),
    "B_p99_ns": ("B", "p99_ns"), "B_requests_per_second": ("B", "requests_per_second"),
    "B_requests": ("B", "requests"), "p99_ns": ("all", "p99_ns"),
    "requests_per_second": ("all", "requests_per_second"),
    "scan_seconds": (None, "scan_seconds"), "cpu_seconds": (None, "cpu_seconds"),
    "peak_rss_bytes": (None, "peak_rss_bytes"), "device_bytes": (None, "device_bytes"),
}


def measures(req):
    if req.get("version") not in (2, 3, 4):
        return MEASURES
    return MEASURES | {
        "A_p50_ns": ("A", "p50_ns"), "A_p95_ns": ("A", "p95_ns"),
        "A_file_reads": ("A", "file_reads"), "B_file_reads": ("B", "file_reads"),
        "A_cache_hits": ("A", "cache_hits"), "B_cache_hits": ("B", "cache_hits"),
        "shared": ("all", "shared"), "slots": (None, "slots"),
        "metadata_and_flights_bytes": (None, "metadata_and_flights_bytes"),
    }


def contrast(metric, workload, reference, value):
    if metric.startswith("B_") and workload in ("alone", "uniform"):
        return None, None, None
    if metric in ("shared", "slots"):
        return reference, value, None
    return reference, value, e.improvement(reference, value, metric.endswith(("per_second", "_cache_hits")))


def jobs(config, inputs):
    if config["version"] == 4:
        from .endurance import jobs as protected_jobs
        yield from protected_jobs(config, inputs)
        return
    if config["version"] == 3:
        from .replica import jobs as panel_jobs
        yield from panel_jobs(config, inputs)
        return
    overhead = POLICIES
    if config["version"] == 2:
        overhead = STUDY if config["workload"] == "mixed" else ()
    for depth in config["depths"]:
        base = dict(depth=depth, inputs=inputs, seed=config["seeds"][0])
        if config["version"] == 2:
            base["workload"] = config["workload"]
        for stage, names, n in [
            ("calibration", ["clock"], 3),
            ("noise", ["same"], config["pairs"]),
            ("comparison", config["candidates"], config["pairs"]),
            ("overhead", overhead, config["pairs"]),
        ]:
            for repeat in range(n):
                for name in names:
                    yield dict(**base, stage=stage, variant=name, repeat=repeat,
                               candidate_first=bool(repeat % 2))


def reference(pairs):
    """Calibration is complete before the first A/A pair."""
    e.require(len(pairs) == 3, "calibration")
    return min(("lru", "clock"), key=lambda name: median(p[name] for p in pairs))


def bind(history, req):
    stage, variant = req["stage"], req["variant"]
    if req["job"]:
        prepared = history.latest[0]
        e.require(prepared["state"] == "accepted", "preparation")
        req["source"] = prepared["payload"]["source"]
    ref = "lru"
    panel = req.get("panel")
    if panel:
        from .replica import duration
        req["epochs"] = duration(history, req)
    if panel and panel.split("-")[0] in ("lru", "q2"):
        ref = panel.split("-")[0]
    elif stage not in ("calibration", "precision"):
        pairs = []
        for i, job in enumerate(history.jobs):
            if (job["depth"] == req["depth"] and job["stage"] == "calibration"
                    and job.get("panel") == ("common" if panel == "opposite" else panel)):
                result = history.latest[i]
                e.require(result["state"] == "accepted", "calibration")
                row = result["payload"]["scores"][0]
                pairs.append(dict(lru=row["reference"], clock=row["value"]))
        ref = reference(pairs)
        if panel == "opposite":
            ref = "clock" if ref == "lru" else "lru"
    if stage == "overhead":
        ref = variant
    candidate = {"same": ref, "other-control": "clock" if ref == "lru" else "lru"}.get(variant, variant)
    req.update(reference=ref, candidate=candidate)
    return req


def verify_row(row, request, name, allocation, observed, binding):
    e.require(set(row) == {"policy", "depth", "seconds", "warm_seconds", "scan_seconds",
                          "cpu_seconds", "peak_rss_bytes", "cache_bytes", "slots",
                          "metadata_and_flights_bytes", "warmup", "A", "B", "all", "device_bytes",
                          "os_cache_hits", "errors", "timeouts", "job"} |
              ({"diagnosis"} if observed else set()) |
              ({"epochs", "settled"} if "epochs" in request else set()))
    if "epochs" in request:
        e.require(request["epochs"] in (1, 4, 16) and row["epochs"] == request["epochs"]
                  and row["settled"] is request.get("settled", False), "duration")
    e.require(row["job"] == binding and row["policy"] == name and row["depth"] == request["depth"],
              "identity")
    small = request["profile"] == "small"
    a, b, slots = (100000, 32768, 4096) if small else (1000, 256, 32)
    a *= request.get("epochs", 1)
    b *= request.get("epochs", 1)
    workload = request.get("workload", "mixed")
    if workload in ("alone", "uniform"):
        b = 0
    e.require([row["cache_bytes"], row["slots"]] == allocation
              and 0 <= row["slots"] * 8192 <= row["cache_bytes"] <= slots * 8192
              and row["metadata_and_flights_bytes"] == row["cache_bytes"] - 8192 * row["slots"],
              "allocation")
    e.require(row["errors"] == row["timeouts"] == 0 and row["device_bytes"] is None
              and row["os_cache_hits"] is None and (0 < row["scan_seconds"] <= row["seconds"] if b else row["scan_seconds"] is None)
              and 0 < row["warm_seconds"] and (workload in ("repeat", "alternate", "recurring") or request.get("reuse_trace") is True
                                             or row["B"]["file_reads"] == b), "metric")
    for section, n in (("A", a), ("B", b), ("all", a+b), ("warmup", a//5)):
        part = row[section]
        seconds = row["warm_seconds" if section == "warmup" else "seconds"]
        e.require(set(part) == {"file_reads", "cache_hits", "shared", "file_bytes", "requests",
                               "p50_ns", "p95_ns", "p99_ns", "requests_per_second"})
        e.require(all(type(v) is int and v >= 0 for k, v in part.items() if k != "requests_per_second")
                  and n == part["requests"] == part["file_reads"] + part["cache_hits"] + part["shared"]
                  and (name != "direct" or part["file_reads"] == n)
                  and (request["depth"] > 1 or part["shared"] == 0)
                  and part["file_bytes"] == part["file_reads"] * 8200
                  and part["p50_ns"] <= part["p95_ns"] <= part["p99_ns"] <= seconds * 1e9 + 1
                  and math.isclose(part["requests_per_second"], n / seconds, rel_tol=1e-12), "metric")
    for field in ("file_reads", "cache_hits", "shared"):
        e.require(row["A"][field] + row["B"][field] == row["all"][field], "metric")
    for field in ("cpu_seconds", "peak_rss_bytes"):
        v = row[field]
        e.require(v is None or (type(v) in (float, int) and math.isfinite(v)
                                and v >= int(field == "peak_rss_bytes")), "metric")
    if request.get("version") in (3, 4) and "panel" in request:
        e.require(row["cpu_seconds"] is not None and row["peak_rss_bytes"] is not None,
                  "memory-probe")
        e.require(not b or row["scan_seconds"] <= 10, "metric")
    if observed and name != "direct":
        diag = row["diagnosis"]["actual"]
        e.require(diag["reads"] == row["all"]["file_reads"]
                  and diag["followers"] == row["all"]["shared"], "replay")


def measure(directory, request, build, execute):
    if not request["job"]:
        args = [request["profile"], str(request["seed"])]
        study = [request["workload"]] if "workload" in request else []
        if request.get("version") in (3, 4):
            study.append("--replica" if request["version"] == 3 else "--protect")
        folder = directory / "source"
        proof = json.loads(execute(["__prepare", folder, *args, *study], verify=True))
        e.check_run(folder, request, build)
        source = dict(attempt=request["attempt"], allocation=proof["allocation"],
                      sha256=e.file_hash([folder / "pages.andar"]))
    else:
        source = request["source"]
        folder = directory.parent / f'0-{source["attempt"]}' / "source"
        e.require(e.file_hash([folder / "pages.andar"]) == source["sha256"], "snapshot")
    if request.get("version") not in (3, 4):
        return run_pair(directory, request, execute, source, folder)
    import os
    import time
    from . import precision
    begin = time.time()
    before = precision.busy_ticks()
    scores, proof = run_pair(directory, request, execute, source, folder)
    busy = precision.load_between(before, precision.busy_ticks())
    try:
        load = os.getloadavg()[0] if busy is None else None
    except (AttributeError, OSError):
        load = None
    proof["context"] = dict(start=begin, finish=time.time(), busy=busy, load=load)
    return scores, proof


def run_pair(directory, request, execute, source, folder):
    args = [request["profile"], str(request["seed"])]
    study = [request["workload"]] if "workload" in request else []
    members = {}
    order = ("candidate", "reference") if request["candidate_first"] else ("reference", "candidate")
    for role in order:
        name = request[role]
        observed = role == "candidate" and request["stage"] == "overhead"
        cmd = ["__trial", folder, *args, name, str(request["depth"])]
        if study:
            cmd.extend(["--study", *study])
        if "epochs" in request:
            e.require(not observed and request["profile"] == "small")
            cmd = ["__epochs", folder, args[1], name, str(request["depth"]), request["workload"],
                   str(request["epochs"]), "1" if request.get("settled") else "0"]
        if observed:
            cmd.append(directory / "order.csv")
        binding = e.digest([request, role])
        raw = execute(cmd, binding=binding)
        (directory / f"{role}.json").write_bytes(raw)
        row = json.loads(raw)
        verify_row(row, request, name, source["allocation"][name], observed, binding)
        members[role] = row
    scores = []
    for metric, (part, key) in measures(request).items():
        values = {role: (row[part] if part else row)[key] for role, row in members.items()}
        scores.append(dict(workload=request.get("workload", "mixed"), candidate=request["candidate"], metric=metric,
                           reference=values["reference"], value=values["candidate"]))
    return scores, dict(source=source, members=members)


def statistics(deltas, noise, exact=False):
    """Paired, inclusive IQR. Freeze the central A/A band before evaluation."""
    values = [v for v in deltas if v is not None]
    count = len(values)
    result = dict(count=count, median=None, low=None, high=None, tolerance=None,
                  outcome="inconclusive")
    if not count:
        return result

    def bounds(xs):
        return quantiles(xs, method="inclusive")[::2] if len(xs) > 1 else (xs[0], xs[0])

    low, high = bounds(values)
    result.update(median=median(values), low=low, high=high)
    if not exact and (len(noise) < 5 or None in noise):
        return result
    tol = 0 if exact else max(map(abs, bounds(noise)))
    result.update(tolerance=tol)
    if count != len(deltas) or (not exact and (count < 5 or tol > 5)):
        return result
    if low > tol:
        result.update(outcome="improved")
    elif high < -tol:
        result.update(outcome="regressed")
    elif low >= -tol and high <= tol:
        result.update(outcome="unchanged")
    return result


def decision(scores, slowest_scan, scan_limit, replica=False):
    """The mixed target is local to one comparison. It cannot change a default."""
    by_name = {s["metric"]: s for s in scores}
    checks = [by_name[k] for k in ("file_bytes", "A_p99_ns", "A_requests_per_second")]
    if min(s["count"] for s in checks) < 5:
        return "insufficient pairs"
    if slowest_scan > scan_limit:
        return "scan limit exceeded"
    mixed = checks[0].get("workload", "mixed") == "mixed"
    if mixed and checks[0]["median"] < 20:
        return "byte target missed"
    if replica and not mixed and checks[0]["median"] < -5:
        return "byte guardrail missed"
    if any(s["median"] < -5 for s in checks[1:]):
        return "A guardrail missed"
    if any(s["outcome"] == "inconclusive" for s in checks):
        return "inconclusive"
    return "mixed target met" if mixed else "control guardrails met"
