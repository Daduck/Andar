import unittest

from bench.observer import check_stock
from . import cpu_modes as cpu, evidence, exposure, observer, scan_groups


def samples():
    return [(f"group {100+i*100} {1000000*i} 0 0\n"
             f"backend 9 2 80 {400000000*i} {i} {i+1} {30*i} {10*i}\n"
             f"complete\nboundary {8*i} 100 {101+i*100}\n").encode() for i in range(5)]


class CpuModes(unittest.TestCase):
    def test_integer_differences_and_legacy_separation(self):
        raw = samples()
        result = cpu.read_probe(b"".join(raw), "sync")
        self.assertEqual(check_stock.recount(raw, "sync", [], modes=True),
                         (result["groups"], result["total"]))
        self.assertEqual(result["total"], dict(user_ticks=120, kernel_ticks=40, cpu_ns=1600000000))
        with self.assertRaises(evidence.Invalid):
            scan_groups.series(raw, "sync", [None]*32)

    def test_incomplete_or_inconsistent(self):
        raw = b"".join(samples())
        for bad in [raw[:-1], raw.replace(b" 60 20", b" 60"),
                    raw.replace(b" 60 20", b" 70 10").replace(b" 30 10", b" 29 11"),
                    raw.replace(b" 60 20", b" 63 20"), raw.replace(b" 100 ", b" 250 ")]:
            with self.assertRaises(evidence.Invalid):
                cpu.read_probe(bad, "sync")

    def test_whole_run_bound_does_not_accumulate(self):
        groups = [dict(backend=dict(user_ticks=2, kernel_ticks=3, cpu_ns=45000000)) for _ in range(4)]
        cpu.totals(groups)
        groups[0]["backend"]["cpu_ns"] -= 1
        with self.assertRaises(evidence.Invalid):
            cpu.totals(groups)

    def test_signed_lead_and_resolution_limits(self):
        def member(us, user, kernel, ns):
            return dict(us=us, cpu=dict(user_ticks=user, kernel_ticks=kernel, cpu_ns=ns))
        a = member(100000, 8, 2, 100000000)
        for b, expected in [(member(160000, 13, 3, 160000000), "unresolved"),
                            (member(150000, 13, 2, 150000000), "user"),
                            (member(150000, 8, 7, 150000000), "kernel"),
                            (member(150000, 12, 0, 120000000), "unresolved")]:
            self.assertEqual(cpu.classify(a, b), expected)
            self.assertEqual(cpu.classify(b, a), expected)

    def test_independent_summary_and_required_check(self):
        base = cpu.read_probe(b"".join(samples()), "sync")
        a = dict(us=1600000, cpu=base["total"], groups=base["groups"])
        b = dict(a, us=1700000, cpu=dict(base["total"], user_ticks=130, cpu_ns=1700000000))
        cells, rows = [], []
        for method, width in observer.CELLS:
            pair = dict(members=[a, b])
            cells.append(dict(method=method, width=width, stream=[pair]*3, cold=[pair]*3))
            rows.extend([dict(method=method, width=width, us=[a["us"], b["us"]],
                              cpu=[a["cpu"], b["cpu"]], segments=[a["groups"], b["groups"]])]*6)
        self.assertTrue(cpu.summary(cells)["sync_user_majority"])
        self.assertEqual(cpu.summary(cells), check_stock.cpu_counts(rows))
        with self.assertRaisesRegex(evidence.Invalid, "group check required"):
            exposure.study(None, None, "cpu-stock", object(), widths_root=object())
