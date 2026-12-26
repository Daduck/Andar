"""Frozen physical replication. Keep the adaptive search and its journal independent."""

from . import evidence as e

POLICY = "second-4096-8"
POLICIES = ("lru", "clock", "direct", "q2", POLICY)
TRANSITION = ("range-2049", "range-2112", "range-2176")
PRIMARY = ("mixed", "repeat", "alone", "alternate", "uniform", "shift-during",
           "shift-after", "overlap", "partial", *TRANSITION)
DEVELOPMENT = 710061
CONFIRM = {"mixed": 710081, "repeat": 710093, "alone": 710117}


def definition(alias, workload, confirmation=False):
    e.require(workload in (CONFIRM if confirmation else PRIMARY), "workload")
    seed = CONFIRM[workload] if confirmation else DEVELOPMENT
    mixed = workload == "mixed" and not confirmation
    candidates = [POLICY]
    if mixed:
        candidates.extend(["q2", "direct"])
    if workload in TRANSITION:
        candidates.append("other-control")
    seconds = 10800 if mixed else 2700
    return dict(version=3, campaign=alias, profile="small", layer="buffered",
                workload=workload, seeds=[seed], depths=[1, 16, 4] if mixed else [1, 16],
                pairs=5, reference="calibrate", scan_limit_seconds=10, candidates=candidates,
                limits=dict(seconds=seconds, cpu_seconds=17*seconds, memory_mib=2048,
                            disk_mib=640, trials=185 if mixed else 70,
                            attempt_seconds=240, retries=1))


def jobs(cfg, inputs):
    from .precision import LENGTHS
    name, seed = cfg["workload"], cfg["seeds"][0]
    ladder = name == "mixed" and seed == DEVELOPMENT
    for depth in cfg["depths"]:
        base = dict(depth=depth, inputs=inputs, seed=seed, workload=name,
                    reuse_trace=name in (*TRANSITION, "overlap", "partial"))

        def pair(panel, stage, variant, i):
            return dict(base, panel=panel, stage=stage, variant=variant, repeat=i,
                        candidate_first=bool(i % 2))

        if ladder:
            for i in range(5):
                for offset in range(3):
                    yield dict(pair("precision", "precision", "same", i),
                               epochs=LENGTHS[(i + offset) % 3])
        panels = ["common"]
        if ladder:
            panels.append("local")
        if name in TRANSITION:
            panels.append("opposite")
        if name == "repeat":
            panels.append("q2")
        for panel in panels:
            if panel in ("common", "local"):
                for i in range(3):
                    yield pair(panel, "calibration", "clock", i)
            for i in range(5):
                yield pair(panel, "noise", "same", i)
            for i in range(5):
                for variant in cfg["candidates"] if panel == "common" else [POLICY]:
                    yield pair(panel, "comparison", variant, i)


def duration(h, req):
    if req["panel"] != "local":
        return req.get("epochs", 4)
    from .precision import choose, LENGTHS
    groups = {n: [] for n in LENGTHS}
    for i, job in enumerate(h.jobs):
        if job["depth"] == req["depth"] and job["stage"] == "precision":
            e.require(h.latest[i]["state"] == "accepted", "calibration")
            groups[job["epochs"]].append(h.latest[i]["payload"]["members"])
    return choose(groups)


def prediction(name, seed, workload):
    import json
    import subprocess
    data = subprocess.check_output([e.BENCH, "__reuse", name, str(seed), "file", workload],
                                   timeout=30)
    return json.loads(data)[workload + "/32768"]
