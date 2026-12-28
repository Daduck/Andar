import tempfile
from pathlib import Path
import unittest
from unittest.mock import patch

from . import pressure as p, sql_monitor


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

    def test_supplement_is_disjoint_and_matches_its_own_rate(self):
        plan = list(p.diagnostics())
        self.assertEqual(len(plan), 42)
        self.assertFalse({t["seed"] for t in plan} & {t["seed"] for t in p.schedule()})
        self.assertEqual(sum(p.params(t)["PARALLEL"] == 2 for t in plan), 5)
        self.assertEqual(sum(p.params(t)["RATE"] == 8000 for t in plan), 22)
        obs = dict(condition="pressure", logged=216000, during=dict(rate=2000, wait99=1))
        with self.assertRaisesRegex(ValueError, "headroom"):
            p.verify_result(plan[20], obs)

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

    def test_monitor_separates_availability_and_validates_display_fields(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            view = lambda: sql_monitor.project([root])["pressure"]
            self.assertEqual(view()["phase"], "Pending")
            (root/"unavailable").write_text("private details")
            self.assertEqual(view()["phase"], "Unavailable")
            self.assertNotIn("private details", str(view()))
            meta = dict(host="private", os="Windows", platform="linux/amd64", revision="a"*40,
                        image=p.IMAGE, source=p.e.digest(p.source()), schedule=p.e.digest(list(p.schedule())))
            p.save(root/"study.json", meta)
            self.assertEqual(view()["hosts"][0]["state"], "Ready")
            self.assertNotIn("private", str(view()))
            with self.assertRaisesRegex(ValueError, "duplicate worker"):
                sql_monitor.project([root, root])
            extra = root/"extra"
            extra.mkdir()
            p.save(extra/"study.json", dict(meta, schedule=p.e.digest(list(p.diagnostics()))))
            study = sql_monitor.project([root], supplement=extra)["pressure"]
            self.assertEqual(len(study["hosts"]), 1)
            self.assertEqual(study["supplement"]["planned"], 42)
            with self.assertRaisesRegex(ValueError, "requires its primary"):
                sql_monitor.project([root], supplement=root)
            (root/"study.json").write_text(p.e.encode(dict(meta, os="private details")))
            with self.assertRaisesRegex(ValueError, "metadata"):
                view()
            self.assertEqual(sql_monitor.exclusion_reason("/private/path"), "Review private receipt")
