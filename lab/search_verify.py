"""Offline reconciliation of private files. No workloads are executed."""

import csv
import json
from . import evidence as e, search_log, search_view


def check_order(path, diagnosis):
    totals = [0] * 5
    with path.open(encoding="ascii", newline="") as stream:
        rows = csv.reader(stream)
        header = next(rows, [])
        e.require(header[-5:] == ["wait_ns", "held_ns", "sleep_ns", "wakes", "copies"], "order")
        count = 0
        for row in rows:
            e.require(len(row) == 18 and int(row[0]) == count and
                      int(row[4]) < int(row[5]) < int(row[9]), "order")
            if count >= 20000:
                for i, value in enumerate(row[-5:]):
                    totals[i] += int(value)
            count += 1
    e.require(count == 152768 and totals == [diagnosis[k] for k in
              ("wait_ns", "held_ns", "sleep_ns", "wakes", "page_copies")], "profile")


def verify(db, root):
    journal = search_log.Journal(db)
    e.require(not journal.active, "recover the interrupted worker first")
    view = search_view.project(db, 1)
    pairs = 0
    for attempt, (job, result, _, _) in zip(journal.accepted_ids, journal.results, strict=True):
        folder = root / "search" / str(attempt)
        stage = job["stage"]
        if stage in ("control", "screen", "quick", "full", "extend"):
            e.require(json.loads((folder / "output").read_bytes()) == result, "screen")
        elif stage == "snapshot":
            e.require(result["attempt"] == attempt and result["seed"] == job["seed"] and
                      e.file_hash([folder / "source/pages.andar"]) == result["sha256"], "snapshot")
        elif stage == "preflight":
            if job.get("research"):
                proof = json.loads((folder / "proof.json").read_bytes())
                e.require(proof == {k: result[k] for k in ("serial", "allocation")}, "replay")
            e.require(e.file_hash([folder / "output"]) == result["inputs"], "inputs")
        else:
            for role in ("reference", "candidate"):
                raw = (folder / (role + ".json")).read_bytes()
                e.require(json.loads(raw) == result[role], "pair")
            if stage == "overhead":
                check_order(folder / "order.csv", result["candidate"]["diagnosis"])
            pairs += 1
    print(e.encode(dict(verified=len(journal.results), pairs=pairs, verdicts=view["verdicts"])))
