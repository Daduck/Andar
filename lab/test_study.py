import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import evidence as e, history, paired, public, report, runner


class Study(unittest.TestCase):
    def test_missing_and_neutral_metrics(self):
        for metric in ("slots", "shared"):
            self.assertEqual(paired.contrast(metric, "mixed", 8, 12), (8, 12, None))
        self.assertEqual(paired.contrast("B_p99_ns", "alone", 0, 0), (None, None, None))
        self.assertEqual(paired.contrast("A_cache_hits", "mixed", 8, 12), (8, 12, 50))

    def test_serial(self):
        for name in paired.WORKLOADS:
            args = [e.BENCH, "__simulate", "tiny", "42", name, "256"]
            data = subprocess.check_output(args)
            self.assertEqual(data, subprocess.check_output(args))
            rows = json.loads(data)["original"]
            self.assertEqual(set(r["policy"] for r in rows), set(paired.STUDY))
            for r in rows:
                self.assertEqual(r["a_misses"] + r["a_hits"], 1000)
                self.assertEqual(r["b_misses"] + r["b_hits"], 0 if name in ("alone", "uniform") else 256)
                self.assertEqual(r["source_bytes"], (r["a_misses"] + r["b_misses"]) * 8192)

    def test_preflight(self):
        for name in ("alone", "repeat", "mixed"):
            cfg = json.loads((e.ROOT / "experiments/concurrency.json").read_bytes())
            cfg.update(version=2, profile="tiny", workload=name, depths=[1])
            cfg["candidates"].extend(["window-32", "resident-2q"])
            cfg["limits"]["trials"] = 1
            build = json.loads(subprocess.check_output([e.BENCH, "identity"]))
            with tempfile.TemporaryDirectory() as tmp, patch.object(e, "identity", return_value={"build": build}):
                root = Path(tmp)
                db = history.connect(root)
                try:
                    history.create(db, cfg)
                    runner.run(db, root, "order")
                    h = history.History(db, "order")
                    self.assertEqual(h.latest[0]["state"], "accepted")
                    attempts, pairs, estimates = report.summarize(h)
                    self.assertEqual(len(attempts), 1)
                    self.assertEqual(len(pairs), len(estimates))
                    self.assertTrue(all(r["measured"] >= 0 for r in pairs if r["metric"] == "rereads"))
                    self.assertEqual(len(h.jobs), 63 if name == "mixed" else 33)
                    self.assertEqual(public.project(h, "test")["attempts"][0]["scores"][0]["workload"], name)
                finally:
                    db.close()
