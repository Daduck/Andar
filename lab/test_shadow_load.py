import unittest

from . import shadow_load as load


class QueueTests(unittest.TestCase):
    def setUp(self):
        self.case = ("pair", 1, 512, "exact", 701, "normal")
        rows = ["pool 16 8256 77824", "producer 0 1000 0 340"]
        for i in range(load.TOTAL):
            rows.append(f"offer 0 {i} {1+(i*5+701)%16} {int(i < 2)} 16")
        rows.extend(["consumer 0 0 12", "match 0 0 1 4 20 60", "match 0 1 20 90 101 1200"])
        self.text = "\n".join(rows)

    def test_completion_and_drain(self):
        r = load.replay(self.case, self.text, 8 << 20)
        self.assertEqual((r["before_stop"], r["matched"], r["pending_at_stop"]), (14, 17, 1))
        self.assertEqual(r["queue_ns"], [11, 16, 16])
        self.assertEqual(r["latency_ns"], [59, 1180, 1180])
        self.assertEqual(r["drain_ns"], 200)
        self.assertEqual(r["matches_by_width"], [0, 0, 1] + [0]*10 + [1, 0, 0])

    def test_out_of_order_same_producer(self):
        swapped = self.text.replace("match 0 0", "match 0 x").replace(
            "match 0 1", "match 0 0").replace("match 0 x", "match 0 1")
        with self.assertRaisesRegex(ValueError, "producer order"):
            load.replay(self.case, swapped, 8 << 20)

    def test_bad_rows(self):
        for old, new in [("match 0 1", "match 0 0"), ("101 1200", "7 1200"),
                         ("offer 0 0 14", "offer 0 0 13"), ("16 8256", "513 8256"),
                         ("1200", "1200\nextra"), ("20 90", "3 90")]:
            with self.assertRaises(ValueError):
                load.replay(self.case, self.text.replace(old, new), 8 << 20)

    def test_order(self):
        cases = list(load.schedule())
        self.assertEqual(len(cases), 54)
        pairs = [row for row in cases if row[0] == "pair" and row[1] == 16]
        self.assertEqual([row[2] for row in pairs[::2]], [32, 512, 32, 512, 32])
