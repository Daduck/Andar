import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from . import object_bills, object_eval as ev, object_model as m, objects


class EvaluationTests(unittest.TestCase):
    def test_bill_follower_timeout_retry_and_truncation(self):
        sim = object_bills.Ledger(m.Profile(depth=1), 51001, m.RANGE)
        lookups = [(0, (0, 0, 1))]*2
        scans = [(0, (1, 1, i)) for i in range(16)]
        with patch.object(m, "fault", side_effect=["delayed", "truncated", None, None]):
            sim.run(lookups, scans)
        self.assertEqual(sim.bills()[:2], [2080, 3920])
        self.assertEqual((sim.gets, sim.followers, sim.retries), (4, 1, 2))
        self.assertTrue(all(answer.ok for group in sim.answers for answer in group))

    def test_arrival_and_completion_boundaries(self):
        a = m.Answer
        rows = [a(m.START-1, m.START, 0, False, False, True),
                a(m.START, m.STOP, 0, False, True, True),
                a(m.START+1, m.STOP+1, 0, False, False, False)]
        view = ev.interval(rows, m.START, m.STOP)
        self.assertEqual((view["offered"], view["done"], view["failed"], view["rereads"]), (2, 1, 1, 1))
        self.assertIsNone(view["p99"])
        self.assertEqual(ev.p99(list(range(200))), 197)
        self.assertIsNone(ev.change(0, 1))

    def test_recovery_requires_three_supported_windows(self):
        rows = [m.Answer(i*10000, i*10000+10, 0, True, False, True) for i in range(400)]
        late = [a._replace(finish=a.finish+1) if a.arrival < m.SECOND else a for a in rows]
        self.assertEqual(ev.recovery(late, rows, 0), 1)
        self.assertEqual(ev.recovery(late[:300], rows, 0), "censored")
        self.assertEqual(ev.recovery(late[:100], rows, 0), "sparse")
        self.assertEqual(ev.recovery(rows, rows, None), "failed")

    def test_worst_database_not_total(self):
        a = dict(tenants=[dict(p99=t, offered=200) for t in (10, 20, None)])
        b = dict(tenants=[dict(p99=t, offered=200) for t in (9, 25, None)])
        self.assertEqual(ev.worst(a, b, "p99"), (-25, 1))

    def test_pause_resume_and_reject_corruption(self):
        def fake(p, seed, check):
            return dict(profile=objects.asdict(p), seed=seed)

        with tempfile.TemporaryDirectory() as tmp, patch.object(objects.subprocess, "check_output",
                side_effect=lambda cmd, **kw: "" if "status" in cmd else "rev"), \
                patch.object(objects.slot, "exclusive"), patch.object(ev, "trial", side_effect=fake):
            root = Path(tmp)
            (root/"paused").touch()
            objects.run(root, 1)
            self.assertEqual(objects.project(root)["state"], "Paused")
            (root/"paused").unlink()
            objects.run(root, 1)
            objects.run(root, 2)
            self.assertEqual(len(list(objects.load(root, replay=True))), 2)
            (root/"000.gz").write_bytes((root/"001.gz").read_bytes())
            with self.assertRaisesRegex(ValueError, "invalid observation"):
                list(objects.load(root))
