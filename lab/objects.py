"""Private, bounded 5b journal. A receipt contains a whole matched seed."""
import argparse
from dataclasses import asdict
from datetime import datetime, timezone
import gzip
import json
from pathlib import Path
import shutil
import subprocess
import time

from . import evidence as e, history, object_eval as review, object_model as model, slot

FILES = ("object_model.py", "object_eval.py", "objects.py")
LIMIT = 4*3600


def plan():
    return [(name, p, seed) for name, p in model.profiles() for seed in review.SEEDS]


def manifest():
    return dict(version=1, price=1, seeds=list(review.SEEDS),
                sources=e.digest([Path(__file__).with_name(f).read_text(encoding="utf-8") for f in FILES]),
                matrix={name: asdict(p) for name, p in model.profiles()})


def write(path, data):
    tmp = path.with_suffix(".tmp")
    with tmp.open("xb") as f:
        f.write(data)
    e.require(not path.exists(), "immutable receipt")
    tmp.rename(path)


def read(path):
    return json.loads(path.read_bytes())


def load(root, replay=False):
    meta = read(root/"plan.json")
    e.require(meta["study"] == manifest(), "different study")
    jobs = plan()
    chain = e.digest(meta)
    elapsed = 0
    receipts = sorted(root.glob("*.receipt"))
    e.require(len(receipts) <= len(jobs), "extra receipt")
    for i, path in enumerate(receipts):
        name, profile, seed = jobs[i]
        rec = read(path)
        e.require(path.name == f"{i:03}.receipt" and rec["previous"] == chain and
                  (rec["profile"], rec["seed"]) == (name, seed), "journal gap")
        marker = read(root/f"{i:03}.start")
        e.require((marker["profile"], marker["seed"], marker["previous"]) == (name, seed, chain)
                  and rec["start"] == e.digest(marker), "start binding")
        elapsed += rec["seconds"]
        e.require(0 < rec["seconds"] <= 120 and elapsed <= LIMIT, "time ceiling")
        raw = gzip.decompress((root/f"{i:03}.gz").read_bytes())
        row = json.loads(raw)
        e.require(e.digest(row) == rec["digest"] and row["profile"] == asdict(profile)
                  and row["seed"] == seed, "invalid observation")
        if replay:
            actual = review.trial(profile, seed, seed == review.SEEDS.start)
            e.require(e.encode(actual).encode() == raw, "replay failure")
        chain = e.digest(rec)
        yield rec, row


def utc():
    return datetime.now(timezone.utc).isoformat()


def run(root, limit):
    root.mkdir(exist_ok=True, parents=True)
    with slot.exclusive(), history.single_worker(root):
        def git(*args):
            return subprocess.check_output(["git", *args], cwd=e.ROOT, text=True).strip()

        e.require(not git("status", "--porcelain"), "unclean checkout")
        meta = dict(study=manifest(), revision=git("rev-parse", "HEAD"))
        path = root/"plan.json"
        if not path.exists():
            write(path, e.encode(meta).encode())
        e.require(meta == read(path), "changed checkout")
        previous, spent, index = e.digest(meta), 0, 0
        for record, _ in load(root):
            index += 1
            previous = e.digest(record)
            spent += record["seconds"]
        jobs = plan()
        while index < len(jobs) and (limit is None or index < limit):
            if (root/"paused").exists():
                break
            e.require(spent+120 <= LIMIT and shutil.disk_usage(root).free > 2**31, "capacity")
            e.require(sum(f.stat().st_size for f in root.iterdir()) < 1000*model.MIB, "storage")
            name, profile, seed = jobs[index]
            marker = root/f"{index:03}.start"
            write(marker, e.encode(dict(profile=name, seed=seed, at=utc(), previous=previous)).encode())
            start = time.perf_counter()
            print(index, name, seed, flush=True)
            row = review.trial(profile, seed, seed == review.SEEDS.start)
            write(root/f"{index:03}.gz", gzip.compress(e.encode(row).encode(), 3, mtime=0))
            seconds = time.perf_counter()-start
            e.require(seconds <= 120, "member ceiling")
            record = dict(profile=name, seed=seed, previous=previous, digest=e.digest(row),
                          start=e.digest(read(marker)),
                          at=utc(), seconds=seconds)
            write(root/f"{index:03}.receipt", e.encode(record).encode())
            previous = e.digest(record)
            spent += seconds
            index += 1
        print(index, "of", len(jobs), previous)


def project(root, replay=False):
    groups, receipts = {}, []
    for rec, row in load(root, replay):
        groups.setdefault(rec["profile"], []).append(row)
        receipts.append(rec)
    panels = {k: review.summarize(rows) for k, rows in groups.items() if len(rows) == len(review.SEEDS)}
    jobs = plan()
    n = len(receipts)
    state = "Finished" if n == len(jobs) else "Paused" if (root/"paused").exists() else "Partial"
    return dict(version=1, state=state, recorded=n, planned=len(jobs), panels=panels,
                latest=receipts[-1]["at"] if receipts else None,
                next=jobs[n][0] if n < len(jobs) else None,
                digest=e.digest(receipts[-1]) if receipts else None)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=("run", "verify", "export", "rest", "wake", "status"))
    parser.add_argument("root", type=Path)
    parser.add_argument("--limit", type=int)
    args = parser.parse_args()
    root = args.root
    if args.action == "run":
        run(root, args.limit)
    elif args.action == "rest":
        (root/"paused").touch()
    elif args.action == "wake":
        (root/"paused").unlink(missing_ok=True)
    else:
        snapshot = project(root, args.action != "status")
        if args.action != "export":
            del snapshot["panels"]
        if args.action == "verify":
            e.require(snapshot["state"] == "Finished", "partial study")
        print(e.encode(snapshot))


if __name__ == "__main__":
    main()
