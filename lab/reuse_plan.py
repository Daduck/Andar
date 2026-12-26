"""Protocol 3. Deterministic two-stage search, then independent file trials."""

from random import Random
from statistics import mean, median
from . import evidence as e, paired, precision, search_plan as plan

ARMS = ("fixed", "random", "adaptive")
SEEDS = ((29, 211), (71, 223), (137, 227))
CONTROLS = (*paired.STUDY, "q2")
PANEL = ("mixed", "repeat", "alternate", "shift-during", "shift-after")
NEW = ("range-1536", "range-2016", "range-2047", "range-2049", "range-2176", "range-3072",
       "below", "at", "above", "twice", "gap-short", "gap-long", "overlap", "interleaved", "partial")
WORKLOADS = (*paired.WORKLOADS, "order-32", *NEW)
HOLDOUT = ((97000381, "mixed"), (97000399, "repeat"), (97000427, "return-jitter"))
FULL = tuple(f"{w}/{k}" for w in (*WORKLOADS, "reverse-16") for k in (16384, 24576, 32768))
QUICK = tuple(f"{w}/{k}" for w in PANEL[:4] for k in (16384, 32768))
EXTEND = tuple(k for k in FULL if k not in QUICK)
CELLS = dict(full=FULL, quick=QUICK, extend=EXTEND)
KNOBS = {"ghost": (2, 6, 9, 12), "feedback": (1, 4, 16, 64), "second": (0, 8, 32, 128)}
SIZES = (1024, 4096, 8192, 16384)
# A Latin square visits each size and parameter in the first four family visits.
SPACE = tuple(f"{family}-{size}-{knobs[(i+j) % 4]}"
              for j in range(4) for i, size in enumerate(SIZES) for family, knobs in KNOBS.items())


def parameters(name):
    family, size, value = name.split("-")
    knob = dict(ghost="probation16", feedback="step", second="period")[family]
    return dict(tags=int(size), **{knob: int(value)})


def priority(values):
    return sum(v < -5 for v in values), -min(values), -mean(values)


def evaluate(rows, controls):
    cells = []
    for key, row in rows.items():
        ref = min((controls[n][key] for n in ("lru", "clock")), key=lambda r: r["source_bytes"])
        e.require(row["reference_slots"] == controls["lru"][key]["slots"]
                  and row["range_pages"] == ref["range_pages"], "coverage")
        cells.append(dict(key=key, reference=ref["policy"], baseline=ref["source_bytes"],
                          delta=e.improvement(ref["source_bytes"], row["source_bytes"])))
    rank = priority([c["delta"] for c in cells])
    return rank, cells


def proposal(arm, seed, ranks):
    order = list(SPACE)
    if arm != "fixed":
        Random(seed).shuffle(order)
    remaining = [n for n in order if n not in ranks]
    if arm != "adaptive":
        return remaining[0], None, "balanced sweep" if arm == "fixed" else "uniform shuffle"
    if not ranks or len(ranks) % 3 == 2:
        return remaining[0], None, "explore"
    for parent in sorted(ranks, key=lambda n: (ranks[n], SPACE.index(n))):
        family, size, param = parent.split("-")
        choices = [n for n in SPACE if n in remaining and n.startswith(family + "-")]
        if choices:
            def distance(name):
                _, a, b = name.split("-")
                return (abs(SIZES.index(int(size)) - SIZES.index(int(a))) +
                        abs(KNOBS[family].index(int(param)) - KNOBS[family].index(int(b))))
            return min(choices, key=distance), parent, "refine best available family"
    return remaining[0], None, "explore"


def rotate(i):
    offset = i % len(ARMS)
    return ARMS[offset:] + ARMS[:offset]


def screens(cfg):
    finalists = {a: [] for a in ARMS}
    seeds = SEEDS[:1] if cfg["preset"] == "explore" else SEEDS
    for index, (search_seed, seed) in enumerate(seeds):
        common = dict(seed=seed, search_seed=search_seed)
        controls = {}
        for name in CONTROLS:
            controls[name] = yield dict(common, stage="full", candidate=name)
        quick = {a: {} for a in ARMS}
        ranks = {a: {} for a in ARMS}
        stale = 0
        for i in range(cfg["rounds"]):
            progress = False
            for arm in rotate(i + index):
                past = ranks[arm]
                name, parent, why = proposal(arm, search_seed, past)
                job = dict(common, stage="quick", arm=arm, round=i+1, candidate=name,
                           parent=parent, why=why, parameters=parameters(name))
                quick[arm][name] = yield job
                rank, _ = evaluate(quick[arm][name], controls)
                progress |= not past or rank < min(past.values())
                past[name] = rank
            stale = 0 if progress else stale + 1
            if (i+1) % 2 == 0 and stale >= cfg["patience"]:
                break

        for i in range(len(ranks["fixed"]) // 2):
            for arm in rotate(i + index):
                order = list(ranks[arm])
                if arm == "adaptive":
                    order.sort(key=lambda n: (ranks[arm][n], SPACE.index(n)))
                name = order[i]
                extra = yield dict(common, stage="extend", arm=arm, round=i+1, candidate=name,
                                   parameters=parameters(name), parent=name,
                                   why="best half" if arm == "adaptive" else "first half")
                rank, _ = evaluate(quick[arm][name] | extra, controls)
                finalists[arm].append((rank, SPACE.index(name), name))
    return {arm: min(items)[-1] for arm, items in finalists.items()}


def cell(base, names, count):
    proof = yield dict(base, stage="preflight", names=["lru", "clock", *names])

    def request(stage, ref, name, i):
        return dict(base, **proof, stage=stage, reference=ref, candidate=name, repeat=i,
                    candidate_first=bool(i % 2))

    calibration = []
    for i in range(3):
        pair = yield request("calibration", "lru", "clock", i)
        calibration.append(dict(zip(("lru", "clock"), plan.metric(pair, "file_bytes"))))
    ref = paired.reference(calibration)
    noise = []
    for i in range(count):
        noise.append((yield request("noise", ref, ref, i)))
    total = count + 4 if plan.unstable(noise) else count
    for i in range(count, total):
        yield request("noise", ref, ref, i)
    changes = {name: [] for name in names}
    for i in range(total):
        for name in names:
            pair = yield dict(request("comparison", ref, name, i), planned=total)
            changes[name].append(plan.deltas([pair], "file_bytes")[0])
    return {name: median(values) for name, values in changes.items()}


def schedule(cfg):
    selected = yield from screens(cfg)
    if cfg["preset"] == "explore":
        return
    finalists = list(dict.fromkeys(selected.values()))
    source = yield dict(stage="snapshot", seed=42, selected=selected)
    lengths = {}
    for depth in (1, 16, 4):
        n = yield from precision.ladder(source, depth, False, research=True)
        lengths[depth] = max(n, 4)

    def test(snapshot, workload, depth, names):
        base = dict(seed=snapshot["seed"], depth=depth, workload=workload, source=snapshot,
                    profile="small", version=2, epochs=lengths[depth], research=True,
                    reuse_trace=workload in NEW or workload == "return-jitter")
        return cell(base, names, cfg["pairs"])

    scores = {n: [] for n in finalists}
    for w in PANEL:
        controls = ["q2", "direct"] if w == "mixed" else ["q2"] if w == "repeat" else []
        for depth in ((1, 16, 4) if w == "mixed" else (1, 16)):
            changes = yield from test(source, w, depth, finalists + controls)
            if depth != 4:
                for n in finalists:
                    scores[n].append(changes[n])
    winner = min(finalists, key=lambda n: (priority(scores[n]), SPACE.index(n)))
    for w in WORKLOADS:
        if w not in PANEL:
            for depth in (1, 16):
                yield from test(source, w, depth, [winner])
    for seed, workload in HOLDOUT:
        fresh = yield dict(stage="snapshot", seed=seed, frozen=winner)
        for depth in (1, 16):
            yield from test(fresh, workload, depth, [winner])
