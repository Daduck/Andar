import json
from pathlib import Path
import sqlite3
import subprocess
import tempfile
import unittest
from unittest.mock import Mock, patch

from . import evidence as e, history as h, runner


class Queue(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = h.connect(self.root)
        self.addCleanup(self.db.close)
        self.config = json.loads((e.ROOT / "experiments/local.json").read_bytes())
        self.config.update(profile="tiny", seeds=[42, 2])
        build = json.loads(subprocess.check_output([e.BENCH, "identity"]))
        # Permit a dirty checkout only for isolated unit tests.
        identity = patch.object(e, "identity", return_value={"build": build})
        identity.start()
        self.addCleanup(identity.stop)

    def init(self, **limits):
        self.config["limits"].update(limits)
        h.create(self.db, self.config)

    def run_queue(self):
        runner.run(self.db, self.root, "first")
        return h.History(self.db, "first")

    def test_control_and_recovery(self):
        self.init()
        with h.single_worker(self.root):
            with self.assertRaises(sqlite3.OperationalError), h.single_worker(self.root):
                self.fail("concurrent worker")
        with h.transaction(self.db):
            stale, duration, lanes, _ = runner.reserve(self.db, self.root, "first")
        h.control(self.db, "first", "pause")
        paused = self.run_queue()
        self.assertEqual(paused.latest[0]["state"], "interrupted")
        self.assertEqual(paused.cpu, duration * lanes)
        self.assertEqual(paused.trials, 1)
        h.control(self.db, "first", "resume")
        result = self.run_queue()
        self.assertEqual(result.control, "finished")
        self.assertEqual(result.trials, 3)
        self.assertEqual([r["state"] for r in result.latest.values()], ["accepted", "accepted"])
        self.assertEqual(len(result.latest[0]["payload"]["scores"]), 10)
        self.assertEqual(result.events, self.run_queue().events)
        with h.transaction(self.db):
            with self.assertRaises(e.Invalid):
                h.finish(self.db, stale, "accepted", 0, 0, scores=[1])
            req = next(row["payload"]["request"] for row in result.events
                       if row["state"] == "running" and row["attempt"] == 2)
            payload = result.latest[0]["payload"]
            h.finish(self.db, req, "accepted", **payload)
            with self.assertRaises(e.Invalid):
                h.finish(self.db, req, "accepted", **(payload | dict(scores=[1])))
        self.assertEqual(result.events, self.run_queue().events)
        for sql in ("UPDATE events SET job=3", "DELETE FROM events"):
            with self.assertRaises(sqlite3.IntegrityError):
                self.db.execute(sql)

    def test_cancel_during_job(self):
        self.init()
        with h.transaction(self.db):
            req, *_ = runner.reserve(self.db, self.root, "first")
        h.control(self.db, "first", "cancel")
        with h.transaction(self.db):
            h.finish(self.db, req, "accepted", 1, 2, scores=[1])
        result = self.run_queue()
        self.assertEqual(result.latest[0]["state"], "cancelled")
        self.assertEqual(result.latest[0]["payload"]["scores"], [])
        self.assertEqual(result.trials, 1)

    def test_disk(self):
        self.init(disk_mib=1)
        result = self.run_queue()
        self.assertEqual((result.control, result.trials), ("exhausted", 0))
        self.assertEqual(result.events[-1]["payload"]["reason"], "disk")

    def test_memory(self):
        self.init()
        with patch.object(runner, "peak_bytes", return_value=300 * h.MIB):
            result = self.run_queue()
        self.assertEqual(result.control, "exhausted")
        self.assertEqual(result.latest[0]["payload"]["reason"], "memory")

    def test_worker_loss_stops_an_active_child(self):
        import os
        out = self.root / "lost"
        with subprocess.Popen([e.BENCH, "__prepare", out, "tiny", "42"], stdin=subprocess.PIPE,
                              stdout=subprocess.DEVNULL, env=dict(os.environ, ANDAR_WATCH_WORKER="1")) as child:
            child.stdin.close()
            self.assertEqual(child.wait(timeout=5), 75)
        self.assertFalse((out / "run.json").exists())

    @patch.object(runner.sys, "platform", "linux")
    def test_exit_without_address_space(self):
        child = Mock(pid=999)
        with patch("builtins.open", side_effect=FileNotFoundError):
            child.wait.return_value = 0
            self.assertEqual(runner.peak_bytes(child), 0)
            child.wait.side_effect = subprocess.TimeoutExpired("bench", 0.05)
            with self.assertRaises(e.Invalid):
                runner.peak_bytes(child)

    def test_cpu_and_time(self):
        self.init(cpu_seconds=4)
        with h.transaction(self.db):
            _, duration, _, _ = runner.reserve(self.db, self.root, "first")
        self.assertEqual(duration, 2)
        result = self.run_queue()
        self.assertEqual(result.events[-1]["payload"]["reason"], "cpu")
        self.assertEqual(result.remaining()["cpu_seconds"], 0)

    def test_stop_after_invalid(self):
        self.init(trials=1)
        with patch.object(e, "simulation", side_effect=e.Invalid("workload")):
            result = self.run_queue()
        self.assertEqual(result.latest[0]["state"], "invalid")
        self.assertFalse(result.latest[0]["payload"]["scores"])
        self.assertEqual(result.events[-1]["payload"]["reason"], "trials")

    def test_limit_validation(self):
        for value in (0, -1, "10", True, 0.1):
            with self.assertRaises(e.Invalid):
                self.init(trials=value)
