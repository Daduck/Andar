import json
from pathlib import Path
from types import SimpleNamespace
import unittest

from bench.observer.check_widths import count
from . import evidence as e, exposure as x, observer
from .test_capture import record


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
    def test_larger_fixture_binds_work_and_disallows_timing(self):
        raw = fixture("x", [1770]*32, False)["x.sql"]
        large = raw.replace(b"1770", b"4425").replace(b"400000", b"1000000")
        large = large.rsplit(b"\n", 1)[0]+b"\n3500003500000"
        self.assertEqual(x.plans(large, False, 1_000_000), [(4425, 0, None)]*33)
        for data, timed, rows in [(raw, False, 1_000_000), (large, True, 1_000_000),
                                  (large, False, 400_000), (large[:-1], False, 1_000_000)]:
            with self.assertRaises(e.Invalid):
                x.plans(data, timed, rows)

    def test_independent_count_rejects_loss_and_wrong_ranges(self):
        steps = [b"STEP prepare\n", b"STEP pass0\n"]
        for i in range(1, 33):
            steps.extend([f"STEP pass{i}\n".encode(), record(b"B", 2*i), record(b"E", 2*i-1)])
        raw = b"".join(steps) + b"STEP answer\n"
        self.assertEqual(count(raw, 64, 1), [[1]]*32)
        changed = bytearray(raw)
        changed[raw.index(b"A1EA")+40] = 1
        for bad in (raw[:-12], bytes(changed), raw.replace(record(b"E", 1), record(b"E", 3))):
            with self.assertRaises(ValueError):
                count(bad, 64, 1)

    def test_widths_are_weighted_by_pages_on_each_measured_pass(self):
        def completed(*lengths):
            return [(SimpleNamespace(done=n), False, False) for n in lengths]

        groups = {f"pass{i}": completed(1, 1, 2) for i in range(1, 33)}
        groups["pass0"] = completed(16)
        groups["answer"] = completed(4)
        groups["pass31"] = completed(1, 1, 1, 1)
        result = x.widths(groups, [4]*32, 128)
        self.assertEqual(result["width_failures"], [31])
        self.assertEqual(result["histograms"][0], [2, 1]+[0]*14)
        self.assertEqual(len(result["histograms"]), 32)
        for width, reads in [(8, [4]*32), (128, [4]*31+[5]), (128, [4]*31)]:
            with self.assertRaises(e.Invalid):
                x.widths(groups, reads, width)

    def test_width_probe_requires_both_profiles_across_all_cells(self):
        cells = [dict(method=m, width=w, buffers={
            str(mb): {p: dict(exposed=True, width_failures=[]) for p in x.PROFILES}
            for mb in x.BUFFERS}) for m, w in observer.CELLS]
        self.assertEqual(x.eligible(cells), list(x.BUFFERS))
        cells[0]["buffers"]["4"]["stream"]["exposed"] = False
        cells[-1]["buffers"]["8"]["cold"]["width_failures"] = [32]
        self.assertEqual(x.eligible(cells), [2, 16])
        with self.assertRaises(e.Invalid):
            x.eligible(cells[:-1])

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
        for smoke, stock in [(False, False), (True, True)]:
            with self.assertRaises(e.Invalid):
                observer.launch(Path("."), "sync", 8, smoke, b"", binary=True,
                                exposure="widths", stock_only=stock)
        with self.assertRaises(e.Invalid):
            observer.launch(Path("."), "sync", 8, False, b"", binary=True, exposure="check")
        with self.assertRaises(e.Invalid):
            observer.launch(Path("."), "sync", 8, True, b"", binary=True, exposure="stock")
