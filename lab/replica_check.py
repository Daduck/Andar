"""Disposable diagnostic on historical inputs. No scores or trials enter the pool."""

import os
from pathlib import Path
import subprocess
import tempfile

from . import evidence as e, paired, public, receipt, replica, slot


def probe(root):
    build = e.identity()["build"]
    workload = "range-2112"
    seed = 42
    expected = {p: replica.prediction(p, seed, workload) for p in replica.POLICIES}
    req = dict(profile="small", seed=seed, version=3, panel="common", layer="buffered",
               stage="comparison", workload=workload, depth=1, job=0, attempt=1,
               reference="q2", candidate=replica.POLICY, candidate_first=False,
               epochs=4, reuse_trace=True, inputs=e.input_hash("small", seed, "study:"+workload))

    def execute(args, verify=False, binding=None):
        env = dict(os.environ, ANDAR_JOB=binding or e.digest(req))
        return subprocess.check_output([e.BENCH, *args], env=env, timeout=240)

    directory = root / "0-1"
    directory.mkdir()
    scores, proof = paired.measure(directory, req, build, execute)
    receipt.allocation(proof["source"], req, expected)
    for row in proof["members"].values():
        pred = expected[row["policy"]]
        for db in "AB":
            e.require(row[db]["file_reads"] == 4 * pred[db.lower()+"_misses"], "replay")
    data = dict(proof, binding=e.digest(req), scores=scores)
    list(public.scores(req, data))
    scores[0]["value"] += 8200
    try:
        list(public.scores(req, data))
    except e.Invalid:
        print("Verified preflight, four-epoch reads, counters and rejection of a changed score.")
    else:
        raise AssertionError("changed score accepted")


if __name__ == "__main__":
    with slot.exclusive(), tempfile.TemporaryDirectory() as tmp:
        probe(Path(tmp))
