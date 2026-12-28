import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from . import pressure as p


class JournalTests(unittest.TestCase):
    def test_schedule(self):
        plan = list(p.schedule())
        self.assertEqual(len(plan), 205)
        self.assertEqual(len({t["seed"] for t in plan}), 104)
        for i in range(0, 202, 2):
            a, b = plan[i:i+2]
            self.assertEqual((a["side"], b["side"]), (a["pair"]%2, 1-a["pair"]%2))
            self.assertEqual(a["seed"], b["seed"])
            if a["stage"] in ("noise", "mixed-noise"):
                self.assertEqual(p.params(a), p.params(b))

    def test_pause_resume_and_corrupt_raw(self):
        def execute(folder, env):
            with p.gzip.open(folder/"raw.gz", "xb") as f:
                f.write(b"synthetic")
            return dict(condition="resident", logged=54000, during=dict(rate=2000, wait99=1))

        meta = dict(image=p.IMAGE, source=p.e.digest(p.source()), schedule=p.e.digest(list(p.schedule())))
        with tempfile.TemporaryDirectory() as tmp, patch.object(p, "identify", return_value=meta), \
                patch.object(p, "resources"), patch.object(p, "execute", side_effect=execute), \
                patch.object(p.slot, "exclusive"):
            root = Path(tmp)
            (root/"paused").touch()
            p.run(root, 1, None)
            self.assertFalse(list(p.records(root)))
            (root/"paused").unlink()
            p.run(root, 1, None)
            p.run(root, 2, None)
            self.assertEqual(len(list(p.records(root))), 2)
            (root/"trial-0000"/"raw.gz").write_bytes(b"truncated")
            with self.assertRaisesRegex(ValueError, "checksum"):
                list(p.records(root, replay=True))

    def test_missing_result_costs_full_reservation(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            meta = dict(image=p.IMAGE, source=p.e.digest(p.source()), schedule=p.e.digest(list(p.schedule())))
            p.save(root/"study.json", meta)
            folder = root/"trial-0000"
            folder.mkdir()
            p.save(folder/"start.json", dict(task=next(p.schedule()), previous=p.e.digest(meta), at=p.utc()))
            record, = list(p.records(root))
            self.assertEqual(record[4:6], (0, p.MAX_SECONDS))
            with self.assertRaises(ValueError):
                p.save(folder/"start.json", {})
