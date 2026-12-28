import unittest

from . import sql_analysis as analysis, sql_report


def observation(p99=100, rate=100, delay=0, scan=None):
    baseline = dict(p99=100, rate=100)
    return dict(before=baseline, scan_seconds=scan,
                during=dict(p99=p99, rate=rate, offered=100, latency_sum=p99*100),
                recovery=[dict(p99=150, rate=100)]*delay + [baseline]*(10-delay))


class AnalysisTests(unittest.TestCase):
    def test_sign_threshold_and_uncertainty(self):
        loss = analysis.summarize([100]*5, [120]*5, 5, 10)
        self.assertEqual(loss["outcome"], "regressed")
        self.assertTrue(loss["material"])
        self.assertEqual(analysis.summarize([100]*5, [120]*5, 5, 5, True)["outcome"], "improved")
        for vals, tolerance in (([100]*4, 1), ([100, 100, 102, 120, 120], 2), ([200]*5, 11)):
            self.assertEqual(analysis.summarize([100]*5, vals, tolerance, 10)["outcome"], "inconclusive")

    def test_noise_and_censored_recovery(self):
        base = observation()
        control = [(base, observation(103, delay=1))]*5
        row = analysis.analyze([(base, observation(125, delay=4))]*5, control)
        self.assertAlmostEqual(row["p99"]["tolerance"], 3)
        self.assertEqual(row["recovery"]["outcome"], "prolonged")
        self.assertNotIn("scan_seconds", row)
        self.assertEqual(analysis.analyze([(base, observation(delay=8))]*5, control)
                         ["recovery"]["outcome"], "censored")

    def test_order_and_panel_separation(self):
        members = []
        for stage in ("noise", "primary"):
            for i in range(5):
                for side in (i%2, 1-i%2):
                    task = dict(stage=stage, condition="cached", clients=1, pair=i, side=side)
                    members.append((task, observation(120 if side and stage=="primary" else 100)))
        self.assertEqual(analysis.comparisons(members[:-1]), [])
        row, = analysis.comparisons(members)
        self.assertEqual(row["p99"]["changes"], [-20]*5)
        with self.assertRaisesRegex(ValueError, "duplicate"):
            analysis.comparisons(members+[members[0]])

    def test_report_distinguishes_censored_and_zero(self):
        self.assertEqual(sql_report.series([None, 0], 0), "?, 0")
        with self.assertRaisesRegex(ValueError, "incomplete host"):
            list(sql_report.report([dict(state="Ready")]))
        reference = observation()
        row = dict(stage="primary", condition="resident", clients=1,
                   **analysis.analyze([(reference, observation(120))]*5,
                                      [(reference, reference)]*5))
        table = list(sql_report.effects([row]))
        self.assertEqual(len(table), 2)
        self.assertEqual(table[0][-1], "regressed (material)")
        self.assertEqual(table[1][1], "done/s")
