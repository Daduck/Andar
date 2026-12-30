import json
from pathlib import Path
import unittest

from . import evidence as e, exposure as x, observer


def fixture(profile, reads, timed=True):
    scan = dict(zip(("Node Type", "Relation Name", "Actual Rows", "Actual Loops"),
                    ("Seq Scan", "fixture", x.ROWS, 1)))
    lines = ["[{\"Plan\":{}}]"]
    for n in [x.PAGES]+reads:
        doc = {"Plan": {"Node Type": "Aggregate", "Plans": [scan], "Actual Rows": 1,
                        "Shared Read Blocks": n, "Shared Hit Blocks": x.PAGES-n}}
        if timed:
            doc["Execution Time"] = 0.125
        lines.append(json.dumps([doc]))
    steps = ["prepare", *[f"pass{i}" for i in range(33)], "answer"]
    return {profile+".settings": b"190000|2MB|16|off|0|sync|8kB\n",
            profile+".events": "".join("STEP "+step+"\n" for step in steps).encode(),
            profile+".sql": "\n".join([*lines, str(x.ANSWER)]).encode()}


class ExposureTests(unittest.TestCase):
    def test_require_every_scan(self):
        for label, floor in (("cold-0-0", 1770), ("stream-0-0", 1328)):
            for change in (0, -1):
                data = fixture(label, [1770]*31+[floor+change])
                member = x.member(data, label, "sync", 8, {}, [], False)
                self.assertEqual(member["exposed"], change == 0)
                self.assertEqual(member["us"], 4000)
                self.assertEqual(member["reads"]+member["hits"], 32*1770)
                self.assertFalse(data)

    def test_wrong_work_and_diagnostic_clock(self):
        raw = fixture("x", [1770]*32)["x.sql"]
        for bad in (raw.replace(b"400000", b"50000"), raw[:-1],
                    raw.replace(b"1770", b"1771"), fixture("x", [1770]*31)["x.sql"]):
            with self.assertRaises(e.Invalid):
                x.plans(bad, True)
        with self.assertRaises(e.Invalid):
            x.plans(raw, False)
        data = fixture("x", [1770]*32, False)
        self.assertIsNone(x.plans(data["x.sql"], False)[0][2])
        with self.assertRaises(e.Invalid):
            x.member(data, "x", "sync", 8, {(1663, 5, 1, 0): (0, 1770)}, [], True)

    def test_no_candidate_timing(self):
        with self.assertRaises(e.Invalid):
            observer.launch(Path("."), "sync", 8, False, b"", binary=True, exposure="check")
        with self.assertRaises(e.Invalid):
            observer.launch(Path("."), "sync", 8, True, b"", binary=True, exposure="stock")
