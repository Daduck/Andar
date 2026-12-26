"""Reproduce the fixed 4b study locally. Keep generated evidence private."""

import argparse
from contextlib import closing
import json
from pathlib import Path
import subprocess

from . import evidence as e, history, paired, public, runner


def definition(name, seed=42):
    mixed = name == "mixed"
    return dict(version=2, campaign=f"study-{name}-{seed}", profile="small", layer="buffered",
                workload=name, seeds=[seed], depths=[1, 16, 4] if mixed else [1, 16],
                pairs=5, reference="calibrate", scan_limit_seconds=10,
                candidates=["other-control", "direct", "scan-resistant", "window-32", "resident-2q"],
                limits=dict(seconds=1800 if mixed else 600, cpu_seconds=30000 if mixed else 10200,
                            memory_mib=768, disk_mib=2560 if mixed else 640,
                            trials=190 if mixed else 67, attempt_seconds=120, retries=1))


def serial(root, orders):
    identity = e.identity()
    results = []

    def replay(name, seed, kib, file=None):
        args = [e.BENCH, "__simulate", "small", str(seed), name, str(kib)]
        if file:
            args.append(file)
        data = subprocess.check_output(args, timeout=30)
        e.require(data == subprocess.check_output(args, timeout=30), "replay")
        results.append(dict(workload=name, seed=seed, kib=kib, orders=json.loads(data),
                            inputs=e.input_hash("small", seed, "study:" + name),
                            observation=e.file_hash([file]) if file else None))

    for name in paired.WORKLOADS:
        for seed in (42, 17):
            for kib in (16384, 32768):
                replay(name, seed, kib)
    for path in orders:
        replay("mixed", 42, 32768, path)
    root.mkdir(exist_ok=True, parents=True)
    with (root / "serial.json").open("x", encoding="utf-8") as out:
        out.write(e.encode(dict(identity=identity, results=results)))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--root", type=Path, default=Path("runs/study"))
    commands = parser.add_subparsers(dest="action", required=True)
    commands.add_parser("serial").add_argument("orders", type=Path, nargs="*")
    for action in ("run", "definition"):
        cmd = commands.add_parser(action)
        cmd.add_argument("workload", choices=paired.WORKLOADS)
        cmd.add_argument("--seed", type=int, choices=[42, 101], default=42)
    args = parser.parse_args()
    root = args.root
    if args.action == "serial":
        return serial(root, args.orders)
    config = definition(args.workload, args.seed)
    if args.action == "definition":
        print(e.encode(config))
        return
    e.require(json.loads((root / "serial.json").read_bytes())["identity"] == e.identity(), "build")
    with closing(history.connect(root)) as db:
        name = config["campaign"]
        if not history.events(db, name):
            history.create(db, config)
        h = history.History(db, name)
        e.require(h.config == config)
        runner.run(db, root, name)
        h = history.History(db, name)
        view = public.project(h, "local")
        print(name, h.control, h.trials, round(view["seconds"], 2), round(h.cpu, 2))
        e.require(h.control == "finished" and len(h.latest) == len(h.jobs)
                  and all(r["state"] == "accepted" for r in h.latest.values()), "incomplete")


if __name__ == "__main__":
    main()
