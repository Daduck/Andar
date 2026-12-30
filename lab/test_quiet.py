import json
import unittest
from unittest.mock import patch

from . import evidence as e, quiet


def fixture():
    scan = {"Node Type": "Seq Scan", "Relation Name": "fixture", "Actual Rows": 50000}
    plan = {"Plans": [scan], "Actual Rows": 1, "Shared Read Blocks": 100, "Shared Hit Blocks": 122}
    lines = [json.dumps([{"Plan": plan, "Execution Time": us/1000}]) for us in [500]+[100]*64]
    steps = ["prepare", *[f"pass{i}" for i in range(65)], "answer"]
    return {"a.settings": b"190000|2MB|16|off|0|sync|8kB\n",
            "a.events": "".join("STEP "+step+"\n" for step in steps).encode(),
            "a.sql": ("\n".join(lines)+"\n8750175000\n").encode()}


class QuietTests(unittest.TestCase):
    def test_exact_work_and_warmup(self):
        files = fixture()
        self.assertEqual(quiet.member(files, "a", "sync", 8),
                         dict(us=6400, reads=6400, hits=7808))
        self.assertFalse(files)

    def test_reject_changed_work(self):
        for key, old, new in (("settings", b"sync", b"worker"), ("events", b"STEP pass10\n", b""),
                              ("sql", b"8750175000", b"0"), ("sql", b"50000", b"49999"),
                              ("sql", b"122", b"121"), ("sql", b"0.1", b"0.0")):
            files = fixture()
            name = "a."+key
            files[name] = files[name].replace(old, new, 1)
            with self.subTest(old=old), self.assertRaises(e.Invalid):
                quiet.member(files, "a", "sync", 8)

    def test_either_direction_and_equal_work(self):
        first = dict(us=1000, reads=6400, hits=7808)
        for us, expected in ((950, True), (1050, True), (949, False), (1051, False)):
            self.assertEqual(quiet.comparison(first, dict(first, us=us))["stable"], expected)
        self.assertFalse(quiet.comparison(first, dict(first, reads=6401, hits=7807))["stable"])

    @patch("lab.quiet.observer.launch")
    @patch("lab.quiet.reference", return_value={"packet": "other"})
    def test_reject_changed_packet_before_launch(self, prior, launch):
        from pathlib import Path
        with self.assertRaises(e.Invalid):
            quiet.study(None, None, Path(__file__))
        launch.assert_not_called()
