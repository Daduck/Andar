"""E7 schedule invariants without a clock, credentials or benchmark."""
from collections import Counter
from pathlib import Path
import tempfile
import unittest

from . import evidence as e, fleet, history, paired, scale, scale_plan as p


class Scale(unittest.TestCase):
    def test_schedule(self):
        defs = p.definitions()
        self.assertEqual(len(defs), 589)
        for cfg in defs.values():
            history.validate(cfg)
        blocks = list(p.blocks())
        self.assertEqual(len(blocks), 18)
        for i in range(0, 18, 3):
            self.assertEqual(len({tuple(c["seeds"][0] for _, c in b) for b in blocks[i:i+3]}), 1)
        for offset in range(3):
            self.assertEqual(Counter(len(dict(b)) for b in blocks[offset::3]), {1: 2, 2: 2, 3: 2})
        for b in blocks:
            self.assertEqual(set(Counter(a for a, _ in b).values()), {6//len(dict(b))})
            self.assertEqual(len(list(paired.jobs(b[0][1], "fixture"))), 13)
        self.assertEqual(len(list(paired.jobs(next(p.stream(3)), "fixture"))), 56)
        cfg = next(p.stream(2))
        with self.assertRaises(e.Invalid):
            history.validate(dict(cfg, seeds=[42]))

    def test_masks(self):
        opts = dict(arm=2, started=1)
        for host in p.HOSTS:
            allowed = {c["campaign"] for c in p.allowed(host)}
            self.assertEqual(p.eligible(opts, p.RECOVERY, host, 1, 0), host == "north")
            self.assertEqual(p.eligible(opts, p.RECOVERY, host, 2, 0), host == "west")
            self.assertFalse(p.eligible(opts, p.RECOVERY, host, 3, 0))
            for size in p.ORDER:
                name = next(p.stream(size))["campaign"]
                self.assertEqual(name in allowed, host in p.HOSTS[:size])
                self.assertEqual(p.eligible(opts, name, host, 1, 1), size == 2 and host != "west")
                self.assertFalse(p.eligible(opts, name, host, 1, 0))
                self.assertFalse(p.eligible(opts, name, host, 1, p.WINDOW+1))

    def test_resume_and_drain(self):
        with tempfile.TemporaryDirectory() as tmp:
            db = fleet.connect(Path(tmp))
            try:
                opts = dict(scale=True, revision="test", group_budget=p.GROUP_LIMITS, ttl=120,
                            budget={k: 3*v for k, v in p.GROUP_LIMITS.items()})
                db.execute("INSERT INTO pool VALUES(1,?)", (e.encode(opts),))
                with history.transaction(db):
                    for alias, cfg in p.schedule():
                        fleet.queue(db, dict(config=cfg, revision="test"), alias,
                                    int(cfg["campaign"] == p.RECOVERY), held=True)
                    scale.check_plan(db)
                    db.execute("UPDATE tasks SET state='accepted' WHERE name=?", (p.RECOVERY,))
                    for i in range(18):
                        self.assertFalse(scale.advance(db, i))
                        self.assertFalse(scale.advance(db, i))
                        self.assertEqual(db.execute(
                            "UPDATE tasks SET state='accepted' WHERE state='queued'").rowcount, 6)
                    for i, size in enumerate(p.ORDER):
                        now = 20 + i*(p.WINDOW+1)
                        self.assertFalse(scale.advance(db, now))
                        self.assertEqual(fleet.settings(db)["arm"], size)
                        self.assertEqual(db.execute(
                            "UPDATE tasks SET state='active' WHERE state='queued'").rowcount, size)
                        self.assertFalse(scale.advance(db, now+1))
                        self.assertFalse(scale.advance(db, now+p.WINDOW))
                        self.assertEqual(fleet.settings(db)["started"], now)
                        self.assertEqual(db.execute(
                            "SELECT count(*) FROM tasks WHERE state='queued'").fetchone()[0], 0)
                        db.execute("UPDATE tasks SET state='accepted' WHERE state='active'")
                    self.assertTrue(scale.advance(db, now+p.WINDOW+1))
                    self.assertEqual(len(fleet.settings(db)["windows"]), 3)
            finally:
                db.close()
