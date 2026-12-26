import json
import os
from pathlib import Path
import subprocess
import tempfile
import unittest

from . import evidence as e


class Evidence(unittest.TestCase):
    def test_sign_and_missing_data(self):
        self.assertEqual(e.improvement(100, 80), 20)
        self.assertEqual(e.improvement(100, 110), -10)
        self.assertEqual(e.improvement(100, 110, higher=True), 10)
        self.assertIsNone(e.improvement(0, 3))
        self.assertIsNone(e.improvement(100, None))
        for value in (float("inf"), float("nan"), -1, True):
            with self.assertRaises(e.Invalid):
                e.improvement(1, value)

    def test_clock_wins_but_lru_remains_the_reference(self):
        request = dict(profile="small", seed=2, layer="simulation", reference="lru",
                       inputs=e.input_hash("small", 2, "simulation"), attempt=1)
        build = json.loads(subprocess.check_output([e.BENCH, "identity"]))
        calls = []

        def execute(args, verify=False):
            calls.append(args[0])
            return subprocess.check_output([e.BENCH, *args], env=dict(os.environ,
                                           ANDAR_JOB=e.digest(request)))

        with tempfile.TemporaryDirectory() as root:
            folder = Path(root) / "trial"
            rows = e.simulation(folder, request, build, execute)
            self.assertEqual(calls, ["demo", "compare"])
            self.assertEqual(len(rows), 10)
            row = next(r for r in rows if r["workload"] == "uniform" and r["candidate"] == "clock")
            self.assertEqual(row["reference"], 87436 * 8192)
            self.assertEqual(row["value"], 87414 * 8192)
            for change in (dict(attempt=2), dict(seed=3), dict(reference="clock"),
                           dict(inputs="wrong"), dict(profile="tiny")):
                with self.assertRaises(e.Invalid):
                    e.check_run(folder, request | change, build)
            with self.assertRaises(e.Invalid):
                e.check_run(folder, request, build | dict(binary_sha256="wrong"))
