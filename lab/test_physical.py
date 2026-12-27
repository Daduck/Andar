from contextlib import closing, redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

from . import evidence as e, fleet, history as h, physical


class Physical(unittest.TestCase):
    def test_review_releases_live_lock(self):
        with tempfile.TemporaryDirectory() as tmp, closing(h.connect(Path(tmp))) as db:
            db.execute("PRAGMA busy_timeout=1")
            h.append(db, "test", "created")
            with h.review_copy(Path(tmp)) as frozen, closing(h.connect(frozen)) as copy:
                copy.execute("BEGIN")
                self.assertEqual(len(h.events(copy, "test")), 1)
                with h.transaction(db):
                    h.append(db, "test", "pause")
                self.assertEqual(len(h.events(copy, "test")), 1)
            self.assertEqual(len(h.events(db, "test")), 2)

    def test_matched_schedule_and_budget(self):
        plan = list(physical.stages())
        for host in physical.HOSTS:
            tasks = [cfg for stage in plan for target, cfg in stage if target == host]
            self.assertEqual(len(tasks), 25)
            for cfg in tasks:
                h.validate(cfg)
            for unit, total in zip(fleet.UNITS, [60000, 1020000, 1500, 11776]):
                self.assertLess(sum(c["limits"][unit] for c in tasks), total)
            batches = [c["seeds"] for c in tasks if c["layer"] == "simulation"]
            self.assertEqual(batches[::2], batches[1::2])
            self.assertEqual(len(set(sum(batches, []))), 20)
        self.assertEqual([len(s) for s in plan[-2:]], [24, 6])

    def test_gates_respect_pause_restart_and_loss(self):
        plan = list(physical.stages())
        with tempfile.TemporaryDirectory() as tmp, closing(fleet.connect(Path(tmp))) as db, \
                redirect_stdout(io.StringIO()):
            db.execute("INSERT INTO pool VALUES(1,?)", (e.encode(dict(revision="test")),))
            for stage in plan:
                for host, cfg in stage:
                    fleet.queue(db, dict(config=cfg, revision="test"), host, 0, held=True)
            with self.assertRaises(e.Invalid):
                physical.advance(db, plan)
            for host in physical.HOSTS:
                fleet.invite(db, host, host)
                info = dict(identity=dict(host=host))
                db.execute("UPDATE workers SET info=?,token='test' WHERE alias=?", (e.encode(info), host))
            self.assertFalse(physical.advance(db, plan))
            first = plan[0][0][1]["campaign"]
            fleet.control(db, "pause", first)
            self.assertFalse(physical.advance(db, plan))
            self.assertFalse(db.execute("SELECT 1 FROM tasks WHERE state='queued'").fetchone())
            fleet.control(db, "resume", first)
            for stage in plan[:-2]:
                self.assertFalse(physical.advance(db, plan))
                db.execute("UPDATE tasks SET state='accepted' WHERE state='queued'")
            self.assertFalse(physical.advance(db, plan))
            db.execute("UPDATE tasks SET state='expired' WHERE state='queued'")
            with self.assertRaises(e.Invalid):
                physical.advance(db, plan)
            self.assertEqual(db.execute("SELECT count(*) FROM tasks WHERE state='held'").fetchone()[0], 6)
