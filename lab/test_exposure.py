import json
from pathlib import Path
from types import SimpleNamespace
import unittest
from unittest.mock import patch

from bench.observer.check_widths import count
from . import evidence as e, exposure as x, observer
from .test_capture import record


def fixture(profile, reads, timed=True, rows=x.ROWS):
    pages = observer.HEAP_PAGES[rows]
    scan = dict(zip(("Node Type", "Relation Name", "Actual Rows", "Actual Loops"),
                    ("Seq Scan", "fixture", rows, 1)))
    lines = ["[{\"Plan\":{}}]"]
    for n in [pages]+reads:
        doc = {"Plan": {"Node Type": "Aggregate", "Plans": [scan], "Actual Rows": 1,
                        "Shared Read Blocks": n, "Shared Hit Blocks": pages-n}}
        if timed:
            doc["Execution Time"] = 0.125
        lines.append(json.dumps([doc]))
    steps = ["prepare", *[f"pass{i}" for i in range(33)], "answer"]
    mb, answer = (2, 560001400000) if rows == x.ROWS else (16, 3500003500000)
    return {profile+".settings": f"190000|{mb}MB|16|off|0|sync|8kB\n".encode(),
            profile+".events": "".join("STEP "+step+"\n" for step in steps).encode(),
            profile+".sql": "\n".join([*lines, str(answer)]).encode()}


class ExposureTests(unittest.TestCase):
    def test_split_requires_full_matrix_and_receipts(self):
        self.assertEqual(observer.PRECHECK["split-stock"], "split-check")
        with self.assertRaises(e.Invalid):
            observer.launch(Path("unused"), "worker", 128, True, b"", binary=True,
                            stock_only=True, exposure="split-stock")
        with patch.object(x, "study", wraps=x.study) as study, self.assertRaises(e.Invalid):
            study(Path("unused"), Path("unused"), "split-stock", widths_root=Path("widths"))
        study.assert_called_once()

    def test_untimed_sequence_counts_and_continuity(self):
        data = {}
        for i, phase in enumerate(("first", "retained", "restart")):
            label = "stream-"+phase
            blocks = [3401, 3500]+[4425]*30
            row = fixture(label, blocks[::-1] if i == 1 else blocks, False, 1_000_000)
            row[label+".settings"] = row[label+".settings"][:-1]+f"|3|{1+i//2}.000000\n".encode()
            events = row.pop(label+".events").removeprefix(b"STEP prepare\n")
            if i != 1:
                row[label+".events"] = events*(2 if i == 0 else 1)
            data.update(row)
        result = x.sequence(data.copy(), "sync", 8, "stream")
        self.assertTrue(result["restarted"] and result["exposed"])
        self.assertEqual(result["differences"], [1, 2, 31, 32])
        for bad in [{"stream-restart.settings": data["stream-first.settings"]},
                    {"stream-retained.settings": data["stream-restart.settings"]},
                    {"stream-first.events": events},
                    {"stream-first.sql": fixture("a", blocks, True, 1_000_000)["a.sql"]}]:
            with self.assertRaises(e.Invalid):
                x.sequence(data | bad, "sync", 8, "stream")
        with self.assertRaises(e.Invalid):
            observer.launch(Path("."), "sync", 8, True, b"", binary=True, exposure="sequence")

    def test_larger_fixture_binds_work_and_separates_timing(self):
        raw = fixture("x", [1770]*32, False)["x.sql"]
        large = fixture("x", [4425]*32, False, 1_000_000)["x.sql"]
        self.assertEqual(x.plans(large, False, 1_000_000), [(4425, 0, None)]*33)
        for data, timed, rows in [(raw, False, 1_000_000), (large, True, 1_000_000),
                                  (large, False, 400_000), (large[:-1], False, 1_000_000)]:
            with self.assertRaises(e.Invalid):
                x.plans(data, timed, rows)

    def test_stock_requires_matching_reference_on_every_pass(self):
        scans = [3401, 4393]*16
        data = fixture("stream-0-0", scans, rows=1_000_000)
        member = x.member(data, "stream-0-0", "sync", 8, {}, [], False, rows=1_000_000)
        self.assertEqual(member["us"], 4000)
        self.assertTrue(member["exposed"])
        ref = dict(cells=[])
        cells = []
        cold = dict(member, profile=[4425]*32, reads=141600, hits=0)
        for m, w in observer.CELLS:
            target = dict(stream=dict(profile=scans), cold=dict(profile=cold["profile"]))
            ref["cells"].append(dict(method=m, width=w, buffers={"16":target}))
            cells.append(dict(method=m, width=w, stream=[x.quiet.comparison(member, member) for _ in range(3)],
                              cold=[x.quiet.comparison(cold, cold) for _ in range(3)]))
        pairs = cells[-1]["stream"]
        pairs[2] = x.quiet.comparison(member, dict(member, us=4200))
        self.assertTrue(x.stock_result(cells, ref)["passed"])
        pairs[2] = x.quiet.comparison(member, dict(member, us=4201))
        self.assertFalse(x.stock_result(cells, ref)["passed"])
        pairs[2] = x.quiet.comparison(member, dict(member, profile=scans[::-1]))
        report = x.stock_result(cells, ref)
        self.assertTrue(report["stable"])
        self.assertFalse(report["same_scans"] or report["passed"])
        pairs.pop()
        with self.assertRaises(e.Invalid):
            x.stock_result(cells, ref)

    def test_stock_refuses_unqualified_journal_before_container_launch(self):
        with self.assertRaises(e.Invalid):
            x.study(None, None, "million-stock")
        study = x.study
        with patch.object(x, "study", return_value={"eligible_mib": []}), patch.object(observer, "launch") as launch:
            with self.assertRaisesRegex(e.Invalid, "exposure gate"):
                study(None, None, "million-stock", Path("unused"), widths_root=Path("reference"))
            launch.assert_not_called()
        with self.assertRaises(e.Invalid):
            observer.launch(Path("."), "sync", 8, True, b"", binary=True, exposure="million-stock")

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

    def test_open_requests_follow_append_order_and_exclude_warmup(self):
        def other(phase, ticket):
            row = bytearray(record(phase, ticket))
            row[8] += 1
            row[40] += 1
            return bytes(row)

        steps = [b"STEP prepare\n", b"STEP pass0\n", record(b"B", 1), record(b"E", 2)]
        for i in range(32):
            t = i*4+3
            a, b = record(b"E", t+1), other(b"B", t+2)
            steps.extend([f"STEP pass{i+1}\n".encode(), record(b"B", t),
                          *((b, a) if i % 2 else (a, b)), other(b"E", t+3)])
        rows = []
        self.assertEqual(count(b"".join(steps)+b"STEP answer\n", 130, 1, overlap=rows), [[2]]*32)
        self.assertEqual([r["overlapping"] for r in rows], [0, 1]*16)
        self.assertEqual([r["peak"] for r in rows], [1, 2]*16)
        self.assertEqual(len({r["sequence"] for r in rows}), 1)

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
