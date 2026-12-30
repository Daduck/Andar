import unittest
from unittest.mock import patch

from bench.observer import check_stock
from . import evidence, exposure, observer, scan_groups


def samples():
    raw = []
    for i in range(5):
        t = 100+i*100
        lines = [f"group {t} {i*1000} 0 0", f"backend 9 2 80 {t} {i} {i+1}",
                 f"worker 10 2 70 {t} 0 1", "worker 11 2 72 10 0 2"]
        if i:
            lines.append(f"worker 12 2 140 {i*10} {i*2} {i}")
        if i >= 3:
            lines.append(f"worker 13 2 345 {i*5} {i} {i}")
        lines.extend(["complete", f"boundary {8*i} 100 {t+1}"])
        raw.append(("\n".join(lines)+"\n").encode())
    return raw


class ScanGroups(unittest.TestCase):
    def test_worker_lifetime_only_once(self):
        rows = scan_groups.series(samples(), "worker", list(range(1, 33)))
        self.assertEqual(rows, check_stock.recount(samples(), "worker", list(range(1, 33))))
        self.assertEqual([r["us"] for r in rows], [36, 100, 164, 228])
        self.assertEqual([len(r["workers"]) for r in rows], [2, 3, 3, 4])
        self.assertEqual([len(r["births"]) for r in rows], [1, 0, 1, 0])
        born, = rows[0]["births"]
        self.assertEqual(born, dict(id=3, start_cs=40, cpu_ns=10, queue_ns=2, slices=1))
        self.assertEqual(rows[1]["workers"][-1], dict(id=3, cpu_ns=10, queue_ns=2, slices=1))
        self.assertNotIn("us", scan_groups.series(samples(), "worker", [None]*32)[0])
        self.assertEqual(scan_groups.series(samples(), "worker", [None]*32),
                         check_stock.recount(samples(), "worker", []))

    def test_ambiguous_evidence(self):
        for before, after in [(b"2 140", b"2 101"), (b"2 140", b"2 201"),
                              (b"12 2", b"12 4"), (b"10 2 70", b"10 2 76"),
                              (b"worker 10", b"worker 14"), (b"9 2 80", b"8 2 80"),
                              (b"80 200", b"80 99"), (b"8 100 201", b"8 250 201"),
                              (b"8 100 201", b"8 100 300"), (b"complete", b"")]:
            raw = samples()
            raw[1] = raw[1].replace(before, after)
            with self.subTest(before=before), self.assertRaises(evidence.Invalid):
                scan_groups.series(raw, "worker", [5]*32)
            with self.subTest(before=before), self.assertRaises(ValueError):
                check_stock.recount(raw, "worker", [5]*32)

    def test_signed_contribution_and_exact_boundary(self):
        def member(values):
            return dict(us=sum(values), groups=[dict(us=n, births=[]) for n in values])
        a = member([50]*4)
        b = member([56, 49, 50, 57])
        pair = scan_groups.compare(dict(members=[b, a]))
        self.assertEqual(pair["delta_us"], [6, -1, 0, 7])
        self.assertTrue(pair["above_limit"])
        edge = dict(members=[a, member([60, 50, 50, 50])])
        self.assertFalse(scan_groups.compare(edge)["above_limit"])
        cells = [dict(stream=[edge]*3, cold=[dict(members=[a, b])]*3)]*4
        self.assertTrue(scan_groups.summary(cells)["majority"])
        cases = [dict(us=[m["us"] for m in pair["members"]],
                      segments=[m["groups"] for m in pair["members"]])
                 for pair in (edge, dict(members=[a, b]))]*12
        self.assertEqual(scan_groups.summary(cells), check_stock.group_counts(cases))
        b["us"] += 1
        with self.assertRaises(evidence.Invalid):
            scan_groups.compare(dict(members=[a, b]))

    def test_timing_requires_untimed_reference(self):
        with patch.object(observer, "launch") as launch:
            with self.assertRaisesRegex(evidence.Invalid, "group check required"):
                exposure.study(None, None, "group-stock", object(), widths_root=object())
            launch.assert_not_called()
        cells, refs = [], []
        for i, (m, w) in enumerate(observer.CELLS):
            row = dict(exposed=True, profile=[4425]*32)
            cells.append(dict(generation=i, method=m, width=w, stream=row, cold=row))
            refs.append(dict(method=m, width=w, buffers={"16": dict(stream=row, cold=row)}))
        self.assertTrue(exposure.qualify_groups(cells, dict(cells=refs))["same_scans"])
        cells[-1]["cold"] = dict(exposed=True, profile=[4424]*32)
        with self.assertRaisesRegex(evidence.Invalid, "read profile"):
            exposure.qualify_groups(cells, dict(cells=refs))
