from contextlib import closing, redirect_stdout
import io
from pathlib import Path
import tempfile
import unittest

from . import endurance as plan, evidence as e, fleet, history as h, sustained


class Dispatch(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        with closing(fleet.connect(self.root)) as db:
            db.execute("INSERT INTO pool VALUES(1,?)", (e.encode({"revision": "stub"}),))
            for host, cfg in plan.schedule():
                fleet.queue(db, dict(config=cfg, revision="stub"), host, 0, held=True)

    def advance(self, now):
        with closing(fleet.connect(self.root)) as db, h.transaction(db), redirect_stdout(io.StringIO()):
            sustained.advance(db, now)
            return dict(db.execute("SELECT name,state FROM tasks")), fleet.settings(db)

    def set_state(self, new, old):
        with closing(fleet.connect(self.root)) as db:
            db.execute("UPDATE tasks SET state=? WHERE state=?", (new, old))

    def test_restart_and_barriers(self):
        for i, block in enumerate(plan.blocks()):
            states, options = self.advance(i)
            self.assertNotIn("started", options)
            self.assertEqual([n for n in states if states[n] == "queued"],
                             [cfg["campaign"] for _, cfg in block])
            self.set_state("accepted", "queued")
        states, options = self.advance(100)
        self.assertEqual(options["started"], 100)
        self.assertEqual(states["confirmation-0-0"], "held")
        self.assertEqual(states["probe-1"], "queued")
        self.assertEqual(states["probe-2"], "held")
        self.set_state("accepted", "queued")
        states, options = self.advance(200)
        self.assertEqual(states["confirmation-0-0"], "queued")
        self.assertEqual(states["probe-2"], "queued")
        self.assertEqual(options["started"], 100)
        self.set_state("accepted", "queued")
        self.advance(300)
        end = 100+plan.WINDOW
        states, options = self.advance(end)
        self.assertEqual(options["finished"], end)
        self.assertEqual(states["probe-4"], "paused")
        self.assertEqual(self.advance(end+100), (states, options))

    def test_loss_freezes_next_stage(self):
        self.advance(0)
        self.set_state("expired", "queued")
        with self.assertRaises(e.Invalid):
            self.advance(100)
