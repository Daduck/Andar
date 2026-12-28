"""Private, read-only projection of independent physical SQL journals."""
import argparse
from pathlib import Path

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
        row.update({name: obs[name] for name in ("before", "during", "after", "timeline", "overlap")})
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
    return dict(row, samples=data)


def host_view(root, label, role, replay=False):
    host = dict(label=label, role=role, state="Pending", detail="No journal received",
                planned=len(list(pressure.schedule())), exclusions=[], rows=[], comparisons=[])
    if not (root/"study.json").is_file():
        return host
    meta = pressure.read(root/"study.json")
    host.update(state="Ready", revision=meta["revision"][:12], platform=meta["platform"])
    accepted = []
    for index, task, begin, end, _, _, _ in pressure.records(root, replay=replay):
        host.update(at=begin["at"], stage=task["stage"])
        if not end:
            host.update(state="In progress", detail=task["stage"]+" · "+task["mode"])
            if (root/f"trial-{index+1:04d}"/"start.json").is_file():
                host["exclusions"].append([index, "interrupted"])
        elif end["state"] == "excluded":
            host.update(at=end["at"], state="Review", detail="Excluded member")
            host["exclusions"].append([index, end["reason"]])
        else:
            obs = end["result"]
            accepted.append((task, obs))
            host["rows"].append(project_observation(task, obs, end["at"]))
            host.update(at=end["at"], state="Between trials", detail=task["stage"])
    host["comparisons"] = sql_analysis.comparisons(accepted)
    if len(accepted) == host["planned"]:
        host.update(state="Finished", detail="All members recorded")
    elif (root/"paused").exists() and host["state"] == "Between trials":
        host.update(state="Paused", detail="No new dispatch")
    return host


def project(roots, cache=None, replay=False):
    hosts, ids, builds = [], set(), set()
    for i, root in enumerate(roots):
        role = ("Primary SQL control", "Independent replication", "Architecture check")[i]
        label = "Worker "+str(i+1)
        if (root/"study.json").is_file():
            meta = pressure.read(root/"study.json")
            e.require(meta["host"] not in ids, "duplicate worker")
            ids.add(meta["host"])
            builds.add(meta["revision"])
            label = meta["os"]+" "+str(i+1)
        hosts.append(host_view(root, label, role, replay))
    e.require(len(builds) <= 1, "different worker revisions")
    latest = max((h["at"] for h in hosts if "at" in h), default=None)
    phase = hosts[0].get("stage", "Pending")
    if all(h["state"] == "Finished" for h in hosts):
        phase = "Finished"
    return dict(version=1, campaigns=[], pressure=dict(hosts=hosts, latest=latest, phase=phase, pilots=[],
        note="One independent journal per machine. A complete comparison needs five local pairs and five controls."))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["serve", "export"])
    parser.add_argument("roots", type=Path, nargs="+")
    parser.add_argument("--port", type=int, default=8789)
    args = parser.parse_args()
    e.require(1 <= len(args.roots) <= 3, "one to three journals")
    if args.action == "serve":
        server.serve(args.roots[0], args.roots[1:], args.port, project=project)
    else:
        e.require(all((p/"study.json").is_file() for p in args.roots), "missing journal")
        print(e.encode(project(args.roots, replay=True)))


if __name__ == "__main__":
    main()
