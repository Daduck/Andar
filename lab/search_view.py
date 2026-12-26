"""Allowlisted E4 view. Holdout identifiers, raw proofs and paths stay private."""

from . import evidence as e, paired, public, search, search_log as log, search_plan as plan
from .search_report import comparisons, label, verdicts

REASONS = public.REASONS | {"time-or-cpu", "coverage", "inputs", "scan-limit"}


def describe(job):
    if not job:
        return None
    stage = job["stage"]
    why = {"precision": "test baseline variation", "settling": "check an extra settling pass",
           "full": "simulate the control matrix", "control": "establish a simulation baseline", "snapshot": "freeze finalists",
           "preflight": "verify complete page contents", "calibration": "choose the byte reference",
           "noise": "measure baseline noise", "comparison": "test the frozen contrast",
           "overhead": "isolate instrumentation cost"}
    result = dict(stage=stage, candidate=job.get("candidate"), arm=job.get("arm"),
                  round=job.get("round"), why=job.get("why", why.get(stage)))
    if "epochs" in job:
        result.update(epochs=job["epochs"], repeat=job.get("repeat", 0) + 1)
    if "depth" in job:
        result.update(workload=label(job), depth=job["depth"])
    return result


def selection(j):
    controls, chosen, history = {}, {}, []
    best = {}
    for job, result, seconds, utc in j.results:
        name = job.get("candidate")
        if job["stage"] == "snapshot":
            chosen = job["selected"]
        if job["stage"] not in ("control", "screen"):
            continue
        if job["stage"] == "control":
            controls[name] = result
            continue
        arm = job["arm"]
        metrics = plan.evaluate(result, controls)
        if arm not in best or metrics["score"] > best[arm][0]:
            best[arm] = metrics["score"], name
        parent = job["parent"] or ("resident-2q" if name.startswith("q") else "window-32")
        history.append(dict(**describe(job), seconds=seconds, utc=utc, parent=parent,
                            parameters=plan.parameters(name), best=best[arm][0], **metrics))
    arms = []
    for arm, (score, name) in best.items():
        group = [r for r in history if r["arm"] == arm]
        selected = chosen.get(arm)
        if selected:
            e.require(name == selected)
        for row in group:
            row["decision"] = ("file validation" if selected else "best screen") if (
                row["candidate"] == name) else "lower robust score"
        hours = j.cost[arm] / 3600
        gain = score - group[0]["score"]
        arms.append(dict(arm=arm, candidate=name, score=score, latest=group[-1]["score"],
                         firstBest=next(r["round"] for r in group if r["candidate"] == name),
                         seconds=j.cost[arm], gainPerHour=gain / hours if hours else None))
    return history, arms


def remaining(j):
    """Count the committed block. Later branches still depend on evidence."""
    job = j.pending
    if not job or j.state in log.STOP:
        return 0
    stage = job["stage"]
    if j.protocol >= 2:
        if stage == "full":
            from .reuse_plan import CONTROLS
            return len(CONTROLS) - CONTROLS.index(job["candidate"])
        if stage in ("quick", "extend"):
            from .reuse_plan import rotate, SEEDS
            index = SEEDS.index((job["search_seed"], job["seed"]))
            order = rotate(job["round"] - 1 + index)
            return len(order) - order.index(job["arm"])
        if stage == "precision":
            done = sum(r["stage"] == stage and r["depth"] == job["depth"] for r, *_ in j.results)
            return (27 if done >= 15 else 15) - done
        if stage == "comparison":
            contrast = next(r for r, *_ in reversed(j.results) if r["stage"] == "preflight")
            names = contrast["names"][2:]
            return len(names)*(job["planned"] - job["repeat"]) - names.index(job["candidate"])
        if stage == "noise":
            base = j.cfg["pairs"]
            return base + (4 if job["repeat"] >= base else 0) - job["repeat"]
        if stage in ("overhead", "settling"):
            return 2*(5-job["repeat"]) - int(stage == "overhead")
        return 3 - job["repeat"] if stage == "calibration" else 1
    if stage == "control":
        return len(paired.STUDY) - len(j.results)
    if stage == "screen":
        return 2 * j.cfg["rounds"] - sum(r[0]["stage"] == stage for r in j.results)
    if stage in ("snapshot", "preflight"):
        return 1
    cell = []
    for prev, pair, _, _ in reversed(j.results):
        if prev["stage"] == "preflight":
            names = prev["names"]
            break
        cell.append((prev, pair))
    if stage == "calibration":
        return 3 - job["repeat"]
    if stage == "overhead":
        total = 10
    else:
        calibration = [dict(zip(("lru", "clock"), plan.metric(p, "file_bytes")))
                       for r, p in cell if r["stage"] == "calibration"]
        references = 1 + int(paired.reference(calibration) != "lru")
        noise = sum(r["stage"] == "noise" for r, _ in cell)
        if stage == "noise":
            total = references * (j.cfg["pairs"] + (4 if job["repeat"] >= j.cfg["pairs"] else 0))
        else:
            total = (len(names) - 2) * (noise // references)
    return total - sum(r["stage"] == stage for r, _ in cell)


def project(db, index, cohorts=None):
    if not db.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='search'").fetchone():
        return None
    j = log.Journal(db)
    updated = db.execute("SELECT utc FROM search ORDER BY seq DESC LIMIT 1").fetchone()[0]
    cfg, state = j.cfg, j.state
    e.require(cfg["preset"] in log.PRESETS and set(cfg) == set(log.config(cfg["preset"]))
              and cfg == log.config(**cfg) and state in (*log.STOP, "pause", "resume", "ready"))
    e.require(j.reason is None or j.reason in REASONS)
    for k, v in cfg.items():
        if k not in ("preset", "hours"):
            public.number(v)
    e.require(all(type(v) is int for v in cfg["hours"]))
    public.number(updated)
    losses = []
    for job, reason, seconds in j.losses:
        e.require(reason in REASONS)
        losses.append(dict(**describe(job), reason=reason, seconds=public.number(seconds)))
    for _, _, seconds, utc in j.results:
        public.number(seconds)
        public.number(utc)
    diagnostics = []
    extra = {}
    if j.protocol >= 2:
        from .precision import summary
        diagnostics = summary(j)
        history, arms, rows = [], [], []
        if j.protocol == 3:
            from .reuse_report import selection as study, verdicts as gates
            history, arms, extra = study(j)
            rows = comparisons(j.results)
    else:
        history, arms = selection(j)
        rows = comparisons(j.results)
    terminal = state in log.STOP
    next_at = None if terminal or state == "pause" else search.window(j, updated)
    used = {k: public.number(j.used[k]) for k in ("trials", "seconds", "cpu_seconds",
                                                  "memory_mib", "disk_mib")}
    used["disk_mib"] += (db.execute("PRAGMA page_count").fetchone()[0] *
                         db.execute("PRAGMA page_size").fetchone()[0] / (1024 * 1024))
    if j.active:
        duration = public.number(j.active["duration"])
        used["seconds"] += duration
        used["cpu_seconds"] += duration * public.number(j.active["lanes"])
        used["disk_mib"] += public.number(j.active["space"])
    os = j.identity["build"]["os"]
    e.require(os in ("windows", "linux", "macos"))
    decisions = gates(rows, state == "finished") if j.protocol == 3 else verdicts(rows, state == "finished")
    # This ordinal is local to one export. Never send the grouping key.
    cohort = index
    if cohorts is not None:
        key = e.digest([j.identity, j.protocol])
        cohort = cohorts.setdefault(key, len(cohorts) + 1)
    return dict(cohort=cohort, deadline=public.number(j.active["duration"]) if j.active else None,
                protocol=j.protocol, research=extra, alias=f"Local search {index}", worker=f"{os.title()} {index}",
                preset=cfg["preset"], state=state, reason=j.reason, utc=updated,
                next=next_at, reserved=bool(j.active), current=None if terminal else describe(j.pending),
                precision=diagnostics, accepted=len(j.results), remaining=remaining(j), losses=losses, arms=arms, history=history,
                used=used, limits={k: cfg[k] for k in used}, rounds=cfg["rounds"],
                armLimit=cfg["arm_seconds"], hours=cfg["hours"], interval=cfg["interval"],
                rows=rows, verdicts=list(decisions))
