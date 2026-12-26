"""Protocol 1. Pure planner, driven only by accepted preceding observations."""

from statistics import mean
from . import evidence as e, paired

SPACE = ("w16t4", "q8", "w8t4", "q2", "w32t16", "q12", "w16t8", "q14",
         "w8t6", "q15", "w32t4", "w16t12")
ARMS = ("fixed", "adaptive")
ENGINE = "short-lru"
HOLDOUT = ((86028121, "mixed"), (86028123, "order-32"))
CELLS = [(name, kib) for name in (*paired.WORKLOADS, "reverse-16") for kib in (16384, 32768)]


def parameters(name):
    if name.startswith("q"):
        return dict(probation16=int(name[1:]))
    width, threshold = map(int, name[1:].split("t"))
    return dict(width=width, threshold=threshold)


def choose(arm, past):
    unused = [c for c in SPACE if c not in past]
    first = unused[0]
    if arm == "fixed":
        return first, None, "fixed order"
    if len(past) < 2:
        return first, None, "shared anchor"
    if (len(past) + 1) % 3 == 0:
        return first, None, "explore"
    for parent in sorted(past, key=past.get, reverse=True):
        family = [c for c in unused if c[0] == parent[0]]
        if family:
            base = parameters(parent)

            def distance(name):
                return sum(abs(v - base[k]) for k, v in parameters(name).items())

            return min(family, key=distance), parent, "refine best available family"
    return first, None, "explore"


def validate_screen(name, rows):
    e.require(set(rows) == {f"{w}/{k}" for w, k in CELLS}, "coverage")
    for w, kib in CELLS:
        r = rows[f"{w}/{kib}"]
        e.require(set(r) == {"policy", "cache_bytes", "slots", "metadata_and_flights_bytes",
                             "a_hits", "b_hits", "a_misses", "b_misses", "rereads",
                             "scan_admissions", "scan_resets", "source_bytes"})
        b = 0 if w in ("alone", "uniform") else 32768
        e.require(r["policy"] == name and r["a_hits"] + r["a_misses"] == 100000
                  and r["b_hits"] + r["b_misses"] == b
                  and r["source_bytes"] == 8192 * (r["a_misses"] + r["b_misses"])
                  and all(type(v) is int and v >= 0 for k, v in r.items() if k != "policy")
                  and r["cache_bytes"] == r["metadata_and_flights_bytes"] + 8192 * r["slots"]
                  and r["cache_bytes"] <= kib * 1024
                  and (r["slots"] > 0 if name != "direct" else
                       r["cache_bytes"] == r["a_hits"] == r["b_hits"] == 0), "allocation")


def verify_serial(job, result, screens):
    """At depth one immediate fills must predict the exact source read counts."""
    if job.get("depth") != 1 or job["seed"] != 42 or job["stage"] == "preflight":
        return
    for role, row in result.items():
        name = "lru" if job[role] == ENGINE else job[role]
        expected = screens[name][job["workload"] + "/32768"]
        e.require(expected["a_misses"] * job.get("epochs", 1) == row["A"]["file_reads"] and
                  expected["b_misses"] * job.get("epochs", 1) == row["B"]["file_reads"] and
                  expected["cache_bytes"] == row["cache_bytes"] and
                  expected["slots"] == row["slots"], "replay")


def evaluate(rows, controls):
    cells = []
    for workload, kib in CELLS:
        key = f"{workload}/{kib}"
        r = rows[key]
        cached = [controls[n][key] for n in ("lru", "clock")]
        ref = min(cached, key=lambda x: x["source_bytes"])
        if r["policy"] != "direct":
            e.require(r["cache_bytes"] == ref["cache_bytes"] and r["slots"] == ref["slots"],
                      "allocation")
        cells.append(dict(workload=workload, mib=kib // 1024, reference=ref["policy"],
                          bytes=r["source_bytes"], baseline=ref["source_bytes"],
                          delta=e.improvement(ref["source_bytes"], r["source_bytes"])))
    avg = mean(c["delta"] for c in cells if c["workload"] != "reverse-16")
    worst = min(c["delta"] for c in cells)
    return dict(mean=avg, worst=worst, score=avg + min(worst, 0) / 2, cells=cells)


def screens(config):
    controls = {}
    for name in paired.STUDY:
        controls[name] = yield dict(stage="control", candidate=name)
    past = {arm: {} for arm in ARMS}
    stale = 0
    for i in range(config["rounds"]):
        progress = False
        for arm in ARMS[::-1] if i % 2 else ARMS:
            tested = past[arm]
            name, parent, why = choose(arm, tested)
            rows = yield dict(stage="screen", arm=arm, round=i+1, candidate=name,
                              parent=parent, why=why, parameters=parameters(name))
            score = evaluate(rows, controls)["score"]
            progress |= not tested or score > max(tested.values())
            tested[name] = score
        stale = 0 if progress else stale + 1
        if stale >= config["patience"]:
            break
    return {arm: max(values, key=values.get) for arm, values in past.items()}


def metric(pair, name):
    part, key = paired.MEASURES[name]
    return tuple((pair[k][part] if part else pair[k])[key] for k in ("reference", "candidate"))


def deltas(pairs, name):
    return [e.improvement(*metric(p, name), higher=name.endswith("per_second")) for p in pairs]


def unstable(pairs):
    return (any(m["seconds"] < .1 for p in pairs for m in p.values())
            or any(paired.statistics(ds, ds)["tolerance"] > 5
                   for ds in (deltas(pairs, k) for k in ("A_p99_ns", "A_requests_per_second"))))


def file_cell(base, finalists, count):
    diagnostic = base["seed"] == 42 and base["workload"] == "mixed"
    names = ["lru", "clock", ENGINE, *finalists]
    if diagnostic:
        names.append("direct")
    proof = yield dict(base, stage="preflight", names=names)

    def request(stage, ref, name, i):
        return dict(base, stage=stage, reference=ref, candidate=name, repeat=i,
                    candidate_first=bool(i % 2), inputs=proof["inputs"],
                    allocation=proof["allocation"])

    calibration = []
    for i in range(3):
        pair = yield request("calibration", "lru", "clock", i)
        calibration.append(dict(zip(("lru", "clock"), metric(pair, "file_bytes"))))
    ref = paired.reference(calibration)
    noise = {name: [] for name in dict.fromkeys(("lru", ref))}
    for i in range(count):
        for name, pairs in noise.items():
            pairs.append((yield request("noise", name, name, i)))
    total = count + 4 if any(map(unstable, noise.values())) else count
    for i in range(count, total):
        for name in noise:
            yield request("noise", name, name, i)
    contrasts = [(ref, n) for n in finalists] + [("lru", ENGINE)]
    if diagnostic:
        contrasts.append(("lru", "direct"))
    for i in range(total):
        for control, name in contrasts:
            yield request("comparison", control, name, i)
    if diagnostic:
        for i in range(5):
            for name in ("lru", ENGINE):
                yield request("overhead", name, name, i)


def schedule(config):
    selected = yield from screens(config)
    if config["preset"] == "check":
        return
    finalists = list(dict.fromkeys(selected.values()))
    cases = [(42, w) for w in paired.WORKLOADS] + list(HOLDOUT)
    source = None
    for seed, workload in cases:
        if not source or seed != source["seed"]:
            source = yield dict(stage="snapshot", seed=seed, selected=selected)
        depths = (1, 16, 4) if seed == 42 and workload == "mixed" else (1, 16)
        for depth in depths:
            base = dict(seed=seed, depth=depth, workload=workload, source=source,
                        profile="small", version=2)
            yield from file_cell(base, finalists, config["pairs"])
