"""Rebuild local decisions and replay each preflight without a running worker."""
import argparse
from contextlib import closing
import hashlib
import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile

from check import invoke, require
from compare import e, language, SEEDS
from order import POLICY


def audit(root, rust):
    uri = (root / "history.sqlite").resolve().as_uri() + "?mode=ro"
    with closing(sqlite3.connect(uri, uri=True)) as db:
        projection = language.project(db)
        require(projection and projection["pending"] == 0 and
                len(projection["completed"]) == projection["total"], "unfinished")
        meta = json.loads(db.execute("SELECT data FROM native WHERE seq=0").fetchone()[0])
        seed = SEEDS[projection["study"]]
        for j, cell in enumerate(projection["completed"]):
            workload, depth = cell["workload"], cell["depth"]
            first = json.loads(db.execute("SELECT data FROM native WHERE seq=?", (30*j+1,)).fetchone()[0])
            proof = first["preflight"]
            order = (root / f"{workload}-{depth}.bin").read_bytes()
            require(hashlib.sha256(order).hexdigest() == proof["order_sha256"], "order digest")
            with tempfile.TemporaryDirectory() as tmp:
                case = Path(tmp) / "trace"
                invoke(rust, Path(tmp), "generate", case, workload, seed)
                require(e.file_hash([case / "input.trace"]) == proof["input_sha256"], "input digest")
                subprocess.run([rust, "observed", POLICY, str(cell["slots"])], cwd=case,
                               check=True, input=order, timeout=30)
        require(projection["completed"][-1]["at"] <= meta["start"]+meta["budget"], "clock")
    return projection


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("rust", type=Path)
    cli.add_argument("roots", nargs="+", type=Path)
    args = cli.parse_args()
    for path in args.roots:
        report = audit(path, args.rust.resolve(strict=True))
        print(report["study"], len(report["completed"]), "cells verified", e.digest(report))
