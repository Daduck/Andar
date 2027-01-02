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

    def test_grouped(self):
        cases = list(lp.grouped())
        self.assertEqual(len(cases), 116)
        for tag, rows in zip(("eight", "sixteen"), (cases[:58], cases[58:])):
            self.assertEqual({r[-1] for r in rows}, {"rotate", tag})
            for case in rows:
                writer, reader = lp.hooks(case)
                self.assertEqual(reader, case[-1]+("-hold" if case[0]=="reader" else ""))
                self.assertTrue(writer.startswith("pace"))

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
