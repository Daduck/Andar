import unittest

from . import lane_pressure as lp


class LanePressureTests(unittest.TestCase):
    def test_schedule(self):
        cases = list(lp.schedule())
        self.assertEqual(len(cases), 78)
        for group in ("one", "reader", "all"):
            rows = [c for c in cases if c[0] == group]
            self.assertEqual(len(rows), 10)
            for x, y in zip(rows[::2], rows[1::2]):
                self.assertEqual(x[:-1], y[:-1])
                self.assertEqual(x[-1], "pace" if x[4]%2 else "rotate")
                self.assertEqual({x[-1], y[-1]}, {"pace", "rotate"})
                self.assertEqual(lp.hooks(x)[0], lp.hooks(y)[0])

    def test_confirmation(self):
        cases = list(lp.confirmation())
        self.assertEqual(len(cases), 322)
        for depth in (1, 16):
            for seed in range(1101, 1106):
                rows = [r for r in cases if r[1] == depth and r[4] == seed and r[0].startswith("block-")]
                self.assertEqual(len(set(rows)), 24)
                self.assertEqual(sum(r[-1] == "rotate" for r in rows[::2]), 6)
                for case in rows:
                    self.assertEqual(lp.hooks(case), ("pace", case[-1]))

    def test_confirmation_requires_equal_work_and_stable_controls(self):
        rows = [dict(case=c, lost=0, within=True, service_total=50 if c[-1]=="sixteen" else 100,
                     pages_s=1, scheduled_ns=[1]*3) for c in lp.confirmation()]
        self.assertTrue(lp.confirmation_result(rows)["service_pass"])
        rows[-1]["lost"] = 1  # A separate reader fault cannot qualify endurance.
        rows[2]["lost"] = 1
        self.assertFalse(lp.confirmation_result(rows)["service_pass"])
        rows[2]["lost"] = 0
        for row in rows:
            kind, _, _, _, seed, *_ = row["case"]
            if seed == 900 and kind.endswith("-1"):
                row["service_total"] = 120
        self.assertFalse(lp.confirmation_result(rows)["service_pass"])
        with self.assertRaises(ValueError):
            lp.confirmation_result(rows[:-1])

    def test_cut_and_delivery(self):
        case = ("one", 16, 2, 50, 1101, "steady", "rotate")
        text = ("offer 1024 0 1 59200000 0 59200010 1\n"
                "offer 1026 0 3 51000000 0 51000010 1\n"
                "offer 1028 0 4 52000000 0 52000010 0\n"
                "offer 1027 0 8 56000000 0 56000010 1\n"
                "match 1026 51000100 51000200\nmatch 1024 59200100 59200200\n"
                "match 1027 59200100 59200200\n")
        row = lp.trace(case, text)
        self.assertEqual((row["waiting"], row["later_even_reads"], row["before_resume"]),
                         ([0, 8], 1, 1))
        with self.assertRaisesRegex(ValueError, "producer"):
            lp.trace(case, text.replace("59200000", "59199999"))
        with self.assertRaisesRegex(ValueError, "reordered"):
            lp.trace((*case[:-1], "pace"), text)
