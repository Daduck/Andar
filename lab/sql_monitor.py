"""Private, read-only projection of independent physical SQL journals."""
import argparse
from datetime import datetime
from functools import partial
from pathlib import Path
import re

from . import evidence as e, pressure, server, sql_analysis, sql_trial


def project_observation(task, obs, at):
    shape = obs["setup"]
    env = pressure.params(task)
    sql, kernel = obs["observed"]["sql"], obs["observed"]["kernel"]
    saved = ("history_hits", "history_reads", "hot_hits", "hot_reads", "bulk_reads",
             "bulk_reuses", "temp_bytes", "temp_files", "reads", "read_bytes", "read_ms")
    resources = ("rbytes", "wbytes", "workingset_refault_file", "stall_us",
                 "usage_usec", "throttled_usec", "nr_throttled")
    row = dict(stage=task["stage"], clients=task["clients"], pair=task["pair"]+1,
               mode=task["mode"], variant=task["variant"], target=task["condition"],
               observed=obs["condition"], at=at, size=shape["history"]//2**20, cap=env["CAP"],
               scans=obs["scans"], seconds=obs["scan_seconds"], bytes=obs["scan_bytes"],
               sql={k: sql.get(k) for k in saved}, kernel={k: kernel.get(k) for k in resources})
    if "during" in obs:
        def interval(s):
            return {k: s[k] for k in ("offered", "rate", "p50", "p95", "p99", "p999", "wait99")}
        row.update({name: interval(obs[name]) for name in ("before", "during", "after")})
        row.update(timeline=[dict(p99=s["p99"], done=s["done"]) for s in obs["timeline"]],
                   overlap=obs["overlap"])
    data = []
    prev = None
    for sample in obs["samples"]:
        k, s = sample["kernel"], sample["sql"]
        step = sql_trial.delta(prev["kernel"], k) if prev else {}
        data.append(dict(at=sample["t"], current=k["current"], file=k["file"], anon=k["anon"],
                         rbytes=step.get("rbytes"), refaults=step.get("workingset_refault_file"),
                         stall=step.get("stall_us"), cpu=step.get("usage_usec"),
                         sessions=s["sessions"], running=s["running"], waiting=s["waiting"],
                         parallel=s["parallel"], wait_io=s["wait_io"]))
        prev = sample

    def numeric(value):
        if isinstance(value, dict):
            return all(type(v) in (float, int, type(None)) for v in value.values())
        if isinstance(value, list):
            return all(map(numeric, value))
        return value is None or type(value) in (float, int)

    e.require(obs["condition"] in sql_trial.PAGES, "invalid observation")
    e.require(numeric(data) and all(numeric(v) for k, v in row.items()
              if k not in {"stage", "mode", "variant", "target", "observed", "at"}), "invalid counter")
    return dict(row, samples=data)


def host_view(root, label, role, replay=False):
    host = dict(label=label, role=role, state="Pending", detail="No journal received",
                planned=len(list(pressure.schedule())), exclusions=[], rows=[], comparisons=[])
    if not (root/"study.json").is_file():
        if (root/"unavailable").is_file():
            host.update(state="Unavailable", detail="Host checks incomplete")
        return host
    meta = pressure.read(root/"study.json")
    if pressure.is_diagnostic(meta):
        host.update(planned=len(list(pressure.diagnostics())), role="Supplemental diagnostics")
    host.update(state="Ready", revision=meta["revision"][:12], platform=meta["platform"])
    accepted = []
    for index, task, begin, end, _, _, _ in pressure.records(root, replay=replay):
        host.update(at=datetime.fromisoformat(begin["at"]).isoformat(), stage=task["stage"])
        if end:
            host["at"] = datetime.fromisoformat(end["at"]).isoformat()
        if not end:
            host.update(state="In progress", detail=task["stage"]+" · "+task["mode"])
            if (root/f"trial-{index+1:04d}"/"start.json").is_file():
                host["exclusions"].append([index, "interrupted"])
        elif end["state"] == "excluded":
            host.update(state="Review", detail="Excluded member")
            host["exclusions"].append([index, exclusion_reason(end["reason"])])
        else:
            obs = end["result"]
            accepted.append((task, obs))
            host["rows"].append(project_observation(task, obs, host["at"]))
            host.update(state="Between trials", detail=task["stage"])
    host["comparisons"] = sql_analysis.comparisons(accepted)
    if len(accepted) == host["planned"]:
        host.update(state="Finished", detail="All members recorded")
    elif (root/"paused").exists() and host["state"] == "Between trials":
        host.update(state="Paused", detail="No new dispatch")
    return host


def exclusion_reason(reason):
    if reason in {"container failure", "memory violation", "unverified residency", "insufficient headroom",
                  "incomplete offered load", "missing overlap", "scan cadence", "incomplete lookup stream",
                  "failed or missing transactions", "transaction log", "report plan", "lookup plan",
                  "scan answer or clock", "partial trial", "telemetry gap", "late telemetry"}:
        return reason
    return "Review private receipt"


def project(roots, cache=None, replay=False, supplement=None):
    hosts, ids, builds = [], set(), set()
    for i, root in enumerate(roots):
        role = ("Primary SQL control", "Independent replication", "Architecture check")[i]
        label = "Worker "+str(i+1)
        if (root/"study.json").is_file():
            meta = pressure.read(root/"study.json")
            e.require(meta["os"] in {"Windows", "Darwin", "Linux"} and
                      meta["platform"] in {"linux/amd64", "linux/arm64"} and
                      re.fullmatch("[a-f0-9]{40}", meta["revision"]), "invalid worker metadata")
            e.require(meta["host"] not in ids, "duplicate worker")
            ids.add(meta["host"])
            builds.add((meta["revision"], meta["schedule"]))
            label = meta["os"]+" "+str(i+1)
        hosts.append(host_view(root, label, role, replay))
    e.require(len(builds) <= 1, "different worker revisions")
    extra = None
    if supplement:
        primary = pressure.read(roots[0]/"study.json")
        side = pressure.read(supplement/"study.json")
        e.require(primary["host"] == side["host"] and primary["platform"] == side["platform"]
                  and not pressure.is_diagnostic(primary) and pressure.is_diagnostic(side),
                  "supplement requires its primary")
        extra = project([supplement], replay=replay)["pressure"]["hosts"][0]
        extra["label"] = hosts[0]["label"]+" supplement"
    journals = hosts + ([extra] if extra else [])
    latest = max((h["at"] for h in journals if "at" in h), default=None)
    available = [h for h in journals if h["state"] != "Unavailable"]
    phase = "Finished" if available else "Unavailable"
    for host in available:
        if host["state"] != "Finished":
            phase = host.get("stage", host["state"])
            break
    return dict(version=1, campaigns=[], pressure=dict(hosts=hosts, latest=latest, phase=phase, supplement=extra,
        note="One independent journal per machine. A complete comparison needs five local pairs and five controls."))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["serve", "export"])
    parser.add_argument("roots", type=Path, nargs="+")
    parser.add_argument("--port", type=int, default=8789)
    parser.add_argument("--supplement", type=Path)
    args = parser.parse_args()
    e.require(1 <= len(args.roots) <= 3, "one to three journals")
    if args.action == "serve":
        server.serve(args.roots[0], args.roots[1:], args.port,
                     project=partial(project, supplement=args.supplement))
    else:
        e.require(all((p/"study.json").is_file() for p in args.roots), "missing journal")
        print(e.encode(project(args.roots, replay=True, supplement=args.supplement)))


if __name__ == "__main__":
    main()
