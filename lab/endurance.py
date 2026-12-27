"""Reviewed input space for the sustained two-machine study."""
from functools import lru_cache

from . import replica

FINALISTS = ("shield-4", "pace-8", "weigh-3")
POLICIES = (*replica.POLICIES, *FINALISTS)
HOSTS = ("north", "south")
CONFIRM = dict(mixed=830011, repeat=830017, alone=830023)
PROBES = 96
WINDOW = 6 * 3600
GROUP_LIMITS = dict(seconds=72000, cpu_seconds=1224000, disk_mib=12288, trials=24000)


def definition(name, purpose, workload, seed):
    matched = purpose in ("solo", "dual")
    depths = [16] if matched else [1, 16]
    if purpose == "primary" and workload == "mixed":
        depths.append(4)
    seconds = 1200 if matched else 7200
    return dict(campaign=name, version=4, purpose=purpose, profile="small",
                layer="buffered", workload=workload, seeds=[seed], depths=depths,
                reference="calibrate", scan_limit_seconds=10, pairs=5,
                candidates=list(FINALISTS[:1] if matched else FINALISTS),
                limits=dict(seconds=seconds, cpu_seconds=seconds*17, memory_mib=2048,
                            disk_mib=640, trials=230, attempt_seconds=240, retries=0))


def diagnostic():
    return definition("file-protect", "solo", "mixed", 42)


def blocks():
    for i in range(5):
        modes = ("solo", "dual")
        for mode in reversed(modes) if i % 2 else modes:
            yield [(HOSTS[j] if mode == "dual" else HOSTS[0],
                    definition(f"{mode}-{i}-{j}", mode, "mixed", 840000+2*i+j))
                   for j in range(2)]


def schedule():
    for block in blocks():
        yield from block
    for purpose, names in (("primary", replica.PRIMARY), ("confirmation", CONFIRM)):
        for i, workload in enumerate(names):
            for j, host in enumerate(HOSTS):
                seed = CONFIRM[workload] if purpose == "confirmation" else 820001
                yield host, definition(f"{purpose}-{i}-{j}", purpose, workload, seed)
    probes = ("mixed", "repeat", "alone", *replica.TRANSITION)
    for i in range(PROBES):
        yield None, definition(f"probe-{i}", "probe", probes[i % len(probes)], 850000+i)


@lru_cache(maxsize=1)
def definitions():
    return {cfg["campaign"]: cfg for _, cfg in schedule()}


def panels(cfg, depth):
    purpose, workload = cfg["purpose"], cfg["workload"]
    if purpose in ("solo", "dual"):
        yield "common", FINALISTS[:1]
        return
    if purpose != "confirmation":
        variants = (*FINALISTS, replica.POLICY)
        if workload == "mixed" and purpose == "primary":
            variants += ("direct", "q2")
        yield "common", variants
    if depth == 4 or purpose == "probe":
        return
    if purpose == "confirmation" or workload in ("mixed", "repeat"):
        for i, candidate in enumerate(FINALISTS):
            yield f"dedicated-{i}", (candidate,)
    if workload == "repeat":
        for ref in ("lru", "q2"):
            if purpose == "confirmation":
                for i, candidate in enumerate(FINALISTS):
                    yield f"{ref}-{i}", (candidate,)
            else:
                yield ref, FINALISTS


def jobs(cfg, inputs):
    purpose = cfg["purpose"]
    epochs = 1 if purpose in ("solo", "dual") else 16 if purpose == "probe" else 4
    for depth in cfg["depths"]:
        for panel, candidates in panels(cfg, depth):
            stages = [("noise", ("same",), 5), ("comparison", candidates, 5)]
            if panel.startswith(("common", "dedicated")):
                stages.insert(0, ("calibration", ("clock",), 3))
            for stage, variants, n in stages:
                for i in range(n):
                    for variant in variants:
                        yield dict(panel=panel, stage=stage, variant=variant, repeat=i,
                                   seed=cfg["seeds"][0], depth=depth, epochs=epochs,
                                   workload=cfg["workload"], inputs=inputs,
                                   reuse_trace=cfg["workload"] in (*replica.TRANSITION, "overlap", "partial"),
                                   candidate_first=bool(i % 2))
