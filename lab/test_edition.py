from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

from . import edition as ed


class EditionTests(unittest.TestCase):
    @staticmethod
    def followup():
        return dict(day="2026-12-30", cells=[
            dict(method=m, width=w, noise=[0, 5, 5.01], matched=[True]*3,
                 records=12, pairs=5, faults=2, replayed=13)
            for m in ("sync", "worker") for w in (8, 128)])

    def test_followup_threshold_and_coverage(self):
        extra = self.followup()
        extra["cells"][0]["matched"][0] = False
        stock, binary = ed.observer_updates(extra, "2026-12-29", "test")
        self.assertEqual(stock["value"], "5 of 12 pairs failed")
        self.assertEqual(binary["value"], "52 pages")
        self.assertEqual(binary["verdict"], "No candidate timing")
        self.assertIsNone(stock["band"])
        with self.assertRaises(ValueError):
            ed.observer_updates(extra, "2026-12-31", "test")
        for bad in (dict(records=11), dict(noise=[1]), dict(matched=[True, 1, True]),
                    dict(width=16), dict(build="private")):
            broken = self.followup()
            broken["cells"][0].update(bad)
            with self.assertRaises(ValueError):
                ed.observer_updates(broken, "2026-12-29", "test")

    def test_followup_preserves_original_snapshot_and_date(self):
        before = {"7b": dict(observer=[1])}
        after = {"7b": dict(observer=[1], followup=self.followup())}
        larger = self.followup()
        for cell in larger["cells"]:
            group = dict(noise=cell.pop("noise"), matched=cell.pop("matched"),
                         low=1770, high=1770, observed=1770)
            cell.update(stream=dict(group, low=1328), cold=group)
        latest = {"7b": dict(after["7b"], exposure=larger)}
        record = dict(pins={}, shapes={}, dates={"7b": "2026-12-29"})
        with patch.dict(ed.d.STUDIES, {"7b": "cells"}, clear=True), \
                patch.object(ed, "review", side_effect=[before, after, latest, latest]), \
                patch.object(ed, "timeline", side_effect=lambda _, dates: [
                    dict(key="7b", day=dates["7b"])]):
            files = ed.package([None]*4, [record]*4)
        history = ed.strict(files["history.json"])
        self.assertEqual([r["day"] for r in history], ["2026-12-30"]*4+["2026-12-29"])
        self.assertEqual(history[2]["value"], "8 of 24 pairs failed")
        for row, expected in zip(history, [after, after, latest, latest, before]):
            raw = files[f'history/7b/{row["source"]}.json']
            self.assertEqual(ed.strict(raw), expected["7b"])
            self.assertEqual(ed.digest(raw), row["source"])
        group["observed"] = 1769
        self.assertIn("Insufficient reads", ed.observer_updates(
            larger, larger["day"], "test", sustained=True)[0]["verdict"])
        group["observed"] = 1771
        with self.assertRaises(ValueError):
            ed.observer_updates(larger, larger["day"], "test", sustained=True)

    def test_checkout_line_endings(self):
        with tempfile.TemporaryDirectory() as folder, patch.object(ed.d, "WEB", Path(folder)):
            for newline in (b"\n", b"\r\n"):
                (Path(folder)/"page").write_bytes(b"test"+newline)
                self.assertEqual(ed.asset("page"), b"test\n")

    def test_guest_keeps_earlier_control_separate(self):
        def study(heap, floor):
            rows = self.followup()
            for cell in rows["cells"]:
                profile = dict(noise=cell.pop("noise"), matched=cell.pop("matched"),
                               low=heap, high=heap, observed=heap)
                cell.update(stream=dict(profile, low=floor), cold=profile)
            return rows

        before = dict(observer=[1], followup=self.followup(), exposure=study(1770, 1328))
        guest = study(4425, 3319)
        guest["day"] = "2026-12-31"
        guest["cells"][0]["stream"]["matched"] = [False, True, True]
        after = dict(before, guest=guest)
        activity = dict(members=48, samples=144, max_gap_ms=500)
        latest = dict(after, guarded=dict(guest, activity=activity))
        record = dict(pins={}, shapes={}, dates={"7b": "2026-12-29"})
        with patch.dict(ed.d.STUDIES, {"7b": "cells"}, clear=True), \
                patch.object(ed, "review", side_effect=[{"7b": r} for r in (before, after, latest, latest)]), \
                patch.object(ed, "timeline", return_value=[]):
            files = ed.package([None]*4, [record]*4)
        events = ed.strict(files["history.json"])
        self.assertEqual(len(events), 8)
        self.assertEqual(events[0]["value"], "9 of 24 pairs failed")
        self.assertIn("Independent guest", events[0]["title"])
        self.assertIn("Diagnostic only", events[0]["verdict"])
        self.assertIn("Guarded guest", events[2]["title"])
        self.assertEqual(events[2]["verdict"], "Unstable")
        self.assertEqual(events[4]["value"], "8 of 24 pairs failed")
        for event, expected in zip(events, [after]*2+[latest]*2+[before]*4):
            self.assertEqual(event["source"], ed.digest(ed.encode(expected)))
        for patch_fields in (dict(members=47), dict(samples=143), dict(max_gap_ms=501),
                             dict(max_gap_ms=True), dict(host="private")):
            row = dict(guest, activity=dict(activity, **patch_fields))
            with self.assertRaisesRegex(ValueError, "host activity"):
                ed.observer_updates(row, guest["day"], "test", sustained=True, guest=True, guarded=True)
        guest["cells"][0]["stream"]["low"] = 3318
        args = (guest, "2026-12-30", "test")
        events = ed.observer_updates(*args, sustained=True, guest=True)
        self.assertIn("Insufficient reads", events[0]["verdict"])
        guest["cells"][0]["stream"]["high"] = 4426
        with self.assertRaises(ValueError):
            ed.observer_updates(*args, sustained=True, guest=True)

    def test_strict_input(self):
        for raw in (b'{"v":1,"v":2}', b'{"cpu":NaN}'):
            with self.assertRaises(ValueError):
                ed.strict(raw)
        for text in ("https://example.org", "/private", "owner@example.org", "10.0.0.1"):
            with self.assertRaises(ValueError):
                ed.fields({"nested": [text]})
        expected = ed.fields({"nested": [{"value": 2}]})
        self.assertNotEqual(expected, ed.fields({"nested": [{"value": 2, "token": 4}]}))

    def test_exact_pin_and_structure(self):
        data = {"cells": [{"number": 2}], "version": 1}
        raw = ed.encode(data)
        with patch.dict(ed.d.STUDIES, {"7a": "cells"}, clear=True), \
                patch.object(ed.d, "read_studies", return_value={"/7a/progress.json": raw}):
            pins = {"7a": ed.digest(raw)}
            shapes = {"7a": ed.fields(data)}
            self.assertEqual(ed.review(None, pins, shapes), {"7a": data})
            for bad in ((pins, {"7a": "bad"}), ({"7a": "bad"}, shapes)):
                with self.assertRaises(ValueError):
                    ed.review(None, *bad)

    def test_immutable_install(self):
        with tempfile.TemporaryDirectory() as folder:
            out = Path(folder)
            old = {"index.html": b"first"}
            first = ed.install(old, out)
            self.assertEqual(first, ed.install(old, out))
            second = ed.install({"index.html": b"second"}, out)
            self.assertNotEqual(first, second)
            self.assertEqual((first/"index.html").read_bytes(), b"first")
            (first/"extra").touch()
            with self.assertRaises(ValueError):
                ed.install(old, out)
