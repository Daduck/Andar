import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch

from . import evidence as e, history, paired, public, report, runner


class Study(unittest.TestCase):
    def test_v2_input_goldens(self):
        # Canonical trace followed by oracle at the recorded 4b revision.
        for name, digest in {
            "mixed": "78da0a8051cb65f427570228981914e2e591053841c766dff5d86b13931a6717",
            "order-16": "9b4b1ff1be6c15668a075de86ce4d1404bf2046daacd85e529ee66761872464d",
            "shift-during": "5e9c26e21ed68ed4c9779d201c4d9bfb402e2707c8ecfc118426e438d8101c77",
            "recurring": "5e2a59f3f052d0ed33d735cb9af51f869498b98b9ed1fbdb2cbe9f52c3dd23d8",
        }.items():
            self.assertEqual(e.input_hash("small", 42, "study:" + name), digest)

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
