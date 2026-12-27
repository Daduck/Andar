"""Allowlisted projection of trusted local journals. Never publish raw event payloads."""

from collections import defaultdict
from contextlib import closing, contextmanager
from datetime import datetime
import json
import math
import os
import sqlite3
import tempfile

from . import evidence as e, endurance, history, paired, replica

REASONS = {"deadline", "memory", "disk", "worker-lost", "keyboard", "trials", "time",
           "cpu", "cancel", "verification", "execution", "schema", "snapshot", "identity",
           "incomplete", "build", "workload", "metric", "allocation", "memory-probe",
           "calibration", "preparation", "replay", "reference", "checksum", "late"}


def number(n):
    e.require(type(n) in (float, int) and math.isfinite(n) and n >= 0)
    return n


def diagnosis(stats):
    fields = {"wakes", "sleep_ns", "held_ns", "wait_ns", "page_copies"}
    orders = {"original", "dispatch", "lookup", "actual"}
    e.require(set(stats) in (fields, fields | orders))
    out = {k: number(stats[k]) for k in fields}
    for key in orders & stats.keys():
        e.require(set(stats[key]) == {"reads", "file_bytes", "a_misses", "followers",
                                      "scan_admissions", "scan_resets"})
        out[key] = {k: number(v) for k, v in stats[key].items()}
    return out


def scores(req, data):
    e.require(data["binding"] == e.digest(req), "identity")
    if req["layer"] == "simulation":
        expected = {(c, p, "source_bytes") for c in e.CASES for p in e.CANDIDATES}
    else:
        expected = {(req.get("workload", "mixed"), req["candidate"], metric) for metric in paired.measures(req)}
        for role in ("reference", "candidate"):
            policy = req[role]
            paired.verify_row(data["members"][role], req, policy, data["source"]["allocation"][policy],
                              role == "candidate" and req["stage"] == "overhead", e.digest([req, role]))
    for row in data["scores"]:
        e.require(set(row) == {"candidate", "workload", "metric", "reference", "value"})
        key = row["workload"], row["candidate"], row["metric"]
        e.require(key in expected)
        expected.remove(key)
        metric = row["metric"]
        for field in ("reference", "value"):
            value = row[field]
            if value is not None:
                number(value)
            if req["layer"] == "buffered":
                part, k = paired.measures(req)[metric]
                raw = data["members"]["candidate" if field == "value" else "reference"]
                e.require((raw[part] if part else raw)[k] == value, "metric")
            else:
                e.require(type(value) is int and value % 8192 == 0)
        left, right, delta = paired.contrast(metric, row["workload"], row["reference"], row["value"])
        yield dict(row, reference=left, value=right, delta=delta)
    e.require(not expected, "incomplete")


def project(h, machine):
    cfg = h.config
    history.validate(cfg)
    e.require(h.control in (*history.STOPS, "pause", "resume", "created"))
    attempts, requests = {}, {}
    samples, noise = defaultdict(list), defaultdict(list)
    slowest = defaultdict(float)
    elapsed = 0
    series = e.digest(h.plan)
    for event in h.events:
        state, job, index = event["state"], event["job"], event["attempt"]
        e.require(event["version"] == 1 and event["campaign"] == cfg["campaign"])
        stamp = datetime.fromisoformat(event["utc"]).isoformat(timespec="milliseconds")
        if job is None:
            e.require(state in (*history.STOPS, "pause", "resume", "created", "confirmation"))
            continue
        data = event["payload"]
        key = number(job), number(index)
        if state == "running":
            req = requests[key] = data["request"]
            e.require(req["series"] == series and req["campaign"] == cfg["campaign"]
                      and (req["job"], req["attempt"]) == key
                      and all(req[k] == v for k, v in h.jobs[job].items()))
            e.require(req.get("workload") == cfg.get("workload") and req["layer"] == cfg["layer"]
                      and req["version"] == cfg["version"] and req["profile"] == cfg["profile"])
            stage = req.get("stage", "simulation")
            policy = req.get("candidate")
            names = {3: replica.POLICIES, 4: endurance.POLICIES}.get(cfg["version"], paired.STUDY)
            e.require(stage in ("simulation", "comparison", "noise", "calibration", "overhead", "precision")
                      and req["reference"] in names and policy in (*names, None)
                      and req.get("depth", 1) in (1, 4, 16))
            attempts[key] = dict(job=job, attempt=index, stage=stage, state="running",
                                 reference=req["reference"], candidate=policy,
                                 seed=number(req["seed"]), depth=req.get("depth", 1),
                                 first=req.get("candidate_first") is True,
                                 start=stamp, time=stamp, scores=[], reason=None, seconds=None,
                                 hours=elapsed / 3600, seq=event["seq"])
            if cfg["version"] == 4:
                e.require(req["epochs"] == h.jobs[job]["epochs"])
                attempts[key].update(panel=req["panel"], epochs=req["epochs"], seed=cfg["purpose"])
            if cfg["version"] == 3:
                e.require(req["panel"] in ("common", "local", "precision", "opposite", "q2")
                          and req["epochs"] in (1, 4, 16))
                attempts[key].update(panel=req["panel"], epochs=req["epochs"],
                                     seed=replica.panel_name(req["seed"]))
            continue
        e.require(state in history.TERMINAL and data["reason"] in (*REASONS, None))
        item = attempts[key]
        req = requests[key]
        number(data["cpu"])
        elapsed += number(data["seconds"])
        item.update(time=stamp, hours=elapsed / 3600, state=state, reason=data["reason"],
                    seconds=data["seconds"], seq=event["seq"])
        if state != "accepted":
            e.require(not data["scores"])
            continue
        panel = item.get("panel"), item.get("epochs")
        if cfg["version"] in (3, 4):
            from datetime import timezone
            context = data["context"]
            e.require(set(context) == {"busy", "load", "start", "finish"})
            busy, load = context["busy"], context["load"]
            e.require((busy is None or number(busy) <= 100) and (load is None or number(load) >= 0))
            for field, stamp_key in (("start", "start"), ("time", "finish")):
                instant = datetime.fromtimestamp(number(context[stamp_key]), timezone.utc)
                item[field] = instant.isoformat(timespec="milliseconds")
        for row in scores(req, data):
            metric = row["metric"]
            group = (panel, item["depth"], item["stage"], item["reference"], row["candidate"],
                     row["workload"], metric)
            samples[group].append(row["delta"])
            band = noise[panel, item["depth"], metric]
            if item["stage"] == "noise":
                band.append(row["delta"])
            stats = paired.statistics(samples[group], band, item["stage"] == "simulation")
            item["scores"].append(dict(**row, **stats))
        if item["stage"] == "comparison":
            scan = next(s for s in item["scores"] if s["metric"] == "scan_seconds")
            group = (panel, item["depth"], item["candidate"], item["reference"])
            slowest[group] = max(slowest[group], scan["reference"] or 0, scan["value"] or 0)
            item["decision"] = paired.decision(item["scores"], slowest[group], cfg["scan_limit_seconds"],
                                               cfg["version"] in (3, 4))
            if cfg["version"] == 4 and cfg["workload"] == "repeat" and item["reference"] == "lru":
                metric = next(s for s in item["scores"] if s["metric"] == "file_bytes")
                if metric["count"] == 5 and metric["median"] < 10:
                    item["decision"] = "repeat target missed"
        if item["stage"] == "overhead":
            item["diagnosis"] = diagnosis(data["members"]["candidate"]["diagnosis"])
    running = any(a["state"] == "running" for a in attempts.values())
    state = h.control
    if running and state not in ("pause", "cancel"):
        state = "running"
    reason = h.events[-1]["payload"].get("reason")
    e.require(reason in (*REASONS, None))
    return dict(alias=cfg["campaign"], machine=machine, layer=cfg["layer"], profile=cfg["profile"],
                generator=cfg["version"], workload=cfg.get("workload", "mixed"),
                state=state, queued=0 if state == "cancel" else len(list(h.pending())),
                total=len(h.jobs), limits=cfg["limits"], remaining=h.remaining(),
                seconds=elapsed, attempts=sorted(attempts.values(), key=lambda a: a["seq"]),
                updated=datetime.fromisoformat(h.events[-1]["utc"]).isoformat(timespec="milliseconds"),
                reason=reason, scan_limit=cfg.get("scan_limit_seconds"))


def confirmed_scores(original, repeat, left, right):
    """Confirmation is per metric. It never replaces a reference or pools samples."""
    for h in (original, repeat):
        e.require(h.control == "finished" and len(h.latest) == len(h.jobs)
                  and all(a["state"] == "accepted" for a in h.latest.values()), "incomplete")
    a, b = original.config, repeat.config
    e.require(a["version"] not in (3, 4) and original.plan["identity"] == repeat.plan["identity"]
              and set(a["seeds"]).isdisjoint(b["seeds"])
              and all(a[k] == b[k] for k in a if k not in ("seeds", "campaign")), "incompatible")

    def estimates(view):
        return {(trial["depth"], trial["reference"], s["candidate"], s["workload"], s["metric"]): s
                for trial in view["attempts"] if trial["stage"] in ("simulation", "comparison")
                for s in trial["scores"]}

    second = estimates(right)
    for key, score in estimates(left).items():
        if key in second and score["outcome"] == second[key]["outcome"] == "improved":
            score["confirmed"] = True


def confirm(db, name, against):
    with history.transaction(db):
        original, repeat = history.History(db, name), history.History(db, against)
        e.require(not any(r["state"] == "confirmation" for r in original.events),
                  "already reviewed")
        confirmed_scores(original, repeat, project(original, "local"), project(repeat, "local"))
        history.append(db, name, "confirmation", against=against)


@contextmanager
def reader(uri):
    with closing(sqlite3.connect(uri, uri=True)) as live:
        live.row_factory = sqlite3.Row
        if not live.execute("SELECT 1 FROM sqlite_master WHERE type='table' AND name='contacts'").fetchone():
            live.execute("BEGIN")
            yield live
            return
        # A long projection must never hold a read transaction over renewals.
        with closing(sqlite3.connect(":memory:")) as copy:
            live.backup(copy, pages=256)
            copy.row_factory = sqlite3.Row
            yield copy


def snapshot(roots, cache=None):
    from . import endurance_view, fleet, language, overview, search_view
    native, hosts, implementations = [], {}, {}
    searches, cohorts = [], {}
    campaigns, machines, seen, pools = [], {}, set(), []
    for root in roots:
        uri = (root / "history.sqlite").resolve().as_uri() + "?mode=ro"
        with reader(uri) as db:
            local = language.project(db)
            if local:
                meta = json.loads(db.execute("SELECT data FROM native WHERE seq=0").fetchone()[0])
                host = hosts.setdefault(meta["host"], len(hosts)+1)
                pin = implementations.setdefault(language.source_group(meta["implementation"]),
                                                 len(implementations)+1)
                native.append(dict(local, host=host, pin=pin))
                continue
            search = search_view.project(db, len(searches) + 1, cohorts)
            if search:
                searches.append(search)
            assignments = {}
            view = overview.project(db, len(pools) + 1, assignments)
            if view:
                pools.append(view)
            if view and "group_budget" in (opts := fleet.settings(db)):
                from . import scale_plan, scale_view
                study = scale_plan if opts.get("scale") else endurance
                summaries = []
                for (name,) in db.execute("SELECT campaign FROM events WHERE state='created' ORDER BY seq"):
                    machine = assignments[name]
                    if study is scale_plan and name == scale_plan.RECOVERY:
                        recovery = history.History(db, name)
                        e.require(recovery.config == scale_plan.definitions()[name])
                        project(recovery, machine)
                        continue
                    key = (uri, name, machine)
                    # Only the live reader caches immutable accepted projections.
                    # Offline exports always revalidate the complete journal.
                    if cache is None or key not in cache:
                        record = history.History(db, name)
                        e.require(record.config == study.definitions()[name])
                        summary = endurance_view.compact(project(record, machine), study=study)
                        if cache is not None:
                            cache[key] = summary
                    else:
                        summary = cache[key]
                    summaries.append(summary)
                if study is scale_plan:
                    e.require(len(summaries) == len(assignments.keys() - {scale_plan.RECOVERY}))
                    view["scale"] = scale_view.project(db, summaries, view, opts)
                else:
                    e.require(len(summaries) == len(assignments))
                    view["sustained"] = endurance_view.project(db, summaries, view, opts)
                continue
            start = len(campaigns)
            profiles = set()
            for row in db.execute("SELECT campaign FROM events WHERE state='created' ORDER BY seq"):
                h = history.History(db, row[0])
                identity = h.plan["identity"]
                system = identity["build"]["os"]
                e.require(system in ("windows", "linux", "macos"))
                machine = machines.setdefault(identity["host"], f"{system.title()} {len(machines)+1}")
                machine = assignments.get(row[0], machine)
                if h.config["version"] == 3 and row[0] in assignments:
                    profiles.add(identity["host"])
                key = (machine, row[0])
                e.require(key not in seen, "duplicate history")
                seen.add(key)
                view = project(h, machine)
                for event in h.events:
                    if event["state"] == "confirmation":
                        repeat = history.History(db, event["payload"]["against"])
                        confirmed_scores(h, repeat, view, project(repeat, machine))
                        view["checked_against"] = repeat.config["campaign"]
                campaigns.append(view)
            if assignments and not pools[-1]["loopback"]:
                rows = [v for v in campaigns[start:] if v["alias"] in assignments and v["generator"] == 3]
                groups = {w["machine"]: w["group"] for w in pools[-1]["workers"]}
                machines_used = {v["machine"] for v in rows}
                if len({groups[m] for m in machines_used}) == len(machines_used) == len(profiles):
                    tasks = db.execute("SELECT state, spec FROM tasks WHERE state!='accepted'")
                    pools[-1]["replication"] = replica.review(
                        rows, ((state, json.loads(spec)["config"]) for state, spec in tasks))
    data = dict(version=1, campaigns=campaigns, pools=pools, searches=searches)
    if native:
        data["native"] = native
    return data


def publish(root, includes=()):
    data = e.encode(snapshot([root, *includes])).encode()
    # With a large idle pool, replacing identical multi-MiB exports every
    # five seconds can write several GiB per hour. Still validate the journal.
    destination = root / "progress.json"
    try:
        if (not destination.is_symlink() and destination.stat().st_size == len(data)
                and destination.read_bytes() == data):
            return data
    except FileNotFoundError:
        pass
    with tempfile.NamedTemporaryFile(dir=root, delete=False) as tmp:
        path = tmp.name
        try:
            tmp.write(data)
            tmp.flush()
            os.fsync(tmp.fileno())
        except BaseException:
            tmp.close()
            os.unlink(path)
            raise
    try:
        os.replace(path, destination)
    finally:
        if os.path.exists(path):
            os.unlink(path)
    return data
