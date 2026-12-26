from copy import deepcopy
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import evidence as e, history, paired, runner


class Paired(unittest.TestCase):
    def test_reference_noise_and_tolerance(self):
        self.assertEqual(paired.reference([dict(lru=5, clock=5)] * 3), "lru")
        self.assertEqual(paired.reference([dict(lru=6, clock=5)] * 3), "clock")
        for values, noise, outcome in [
            ([8]*5, [1]*5, "improved"), ([-8]*5, [1]*5, "regressed"),
            ([8]*5, [6]*5, "inconclusive"), ([-1]*5, [2]*5, "unchanged"),
            ([8]*4, [1]*5, "inconclusive"), ([0, 0, 2, 4, 5], [1]*5, "inconclusive"),
        ]:
            self.assertEqual(paired.statistics(values, noise)["outcome"], outcome)

    def test_joint_target(self):
        rows = [dict(metric=k, count=5, median=v, outcome="improved") for k,v in
                zip(("file_bytes", "A_p99_ns", "A_requests_per_second"), (20, 2, 1))]
        self.assertEqual(paired.decision(rows, 1, 10), "mixed target met")
        self.assertEqual(paired.decision(rows, 11, 10), "scan limit exceeded")
        rows[1].update(outcome="inconclusive")
        self.assertEqual(paired.decision(rows, 1, 10), "inconclusive")
        rows[2].update(median=-6)
        self.assertEqual(paired.decision(rows, 1, 10), "A guardrail missed")
        rows[0].update(median=19)
        self.assertEqual(paired.decision(rows, 1, 10), "byte target missed")

    def test_order_and_binding(self):
        config = json.loads((e.ROOT / "experiments/concurrency.json").read_bytes())
        config.update(profile="tiny", depths=[1])
        config["limits"]["trials"] = 4
        jobs = list(paired.jobs(config, "test"))
        for stage, variant in (("noise", "same"), ("overhead", "scan-resistant"),
                               ("comparison", "scan-resistant")):
            self.assertEqual([j["candidate_first"] for j in jobs
                              if j["stage"] == stage and j["variant"] == variant],
                             [False, True, False, True, False])
        build = json.loads(subprocess.check_output([e.BENCH, "identity"]))
        with tempfile.TemporaryDirectory() as tmp, patch.object(e, "identity", return_value={"build": build}):
            root = Path(tmp)
            db = history.connect(root)
            try:
                history.create(db, config)
                runner.run(db, root, "order")
                h = history.History(db, "order")
            finally:
                db.close()
            self.assertEqual(h.trials, 4)
            self.assertTrue(all(r["state"] == "accepted" for r in h.latest.values()))
            req = next(r["payload"]["request"] for r in h.events
                       if r["state"] == "running" and r["job"] == 3)
            proof = h.latest[3]["payload"]
            ref = req["reference"]
            self.assertEqual(ref, req["candidate"])
            self.assertEqual(ref, h.request(10)["reference"])
            for key, value in (("job", "wrong"), ("seconds", -1), ("device_bytes", 0),
                               ("cache_bytes", 3), ("depth", 4), ("A", {})):
                row = deepcopy(proof["members"]["reference"])
                row[key] = value
                with self.assertRaises((e.Invalid, KeyError)):
                    paired.verify_row(row, req, ref, proof["source"]["allocation"][ref],
                                      False, e.digest([req, "reference"]))
