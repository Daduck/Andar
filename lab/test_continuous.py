import copy
import json
import unittest

from . import continuous as c, evidence as e


def fixture(stride):
    lines = []
    for actor in range(stride):
        lines.append(f"actor {actor} 1 1")
        for w in range(2):
            base = w*c.RATE
            pages, tag, widths, owners = c.expected(base % 4096, stride, actor)
            count = c.RATE//stride
            bins = [count]+[0]*6
            last = base+c.RATE-stride+actor
            lines.append(e.encode([w, base+actor, last, count, pages, tag+base*pages,
                                   last*50000+100, 0, 0, 1 if stride == 16 else 0,
                                   widths, owners, bins, bins, 0, 0]))
    return "\n".join(lines+["sample"])


class ContinuousTests(unittest.TestCase):
    def setUp(self):
        self.data = dict(seconds=2, peak=1, logs=[fixture(16), fixture(2)], memory=[])

    def test_limit(self):
        self.assertTrue(c.replay(self.data)["passed"])
        for n in (200, 201):
            record = copy.deepcopy(self.data)
            record["logs"][0] = record["logs"][0].replace(
                "[1250,0,0,0,0,0,0]", f"[{1250-n},0,0,0,0,{n},0]", 1)
            self.assertEqual(c.replay(record)["passed"], n == 200)

    def test_reject(self):
        for old, new in (("actor 0", "actor 1"), ("[0,0,19984", "[0,0,19985"),
                         ("[1250,0", "[1249,0"), ("sample", "extra")):
            record = copy.deepcopy(self.data)
            record["logs"][0] = record["logs"][0].replace(old, new, 1)
            with self.assertRaises(ValueError):
                c.replay(record)
        self.data["seconds"] = 300
        with self.assertRaises(ValueError):
            c.replay(self.data)

    def test_summary_separates_drain(self):
        record = copy.deepcopy(self.data)
        record["logs"][0] = record["logs"][0].replace(
            "[1250,0,0,0,0,0,0]", "[1049,0,0,0,0,201,0]", 1)
        overview = c.summary(c.replay(record))
        self.assertEqual((overview["measured"], overview["drain"]), (1, 1))
        self.assertEqual(overview["minutes"][0][0], 201)
        self.assertFalse(overview["passed"])

    def test_opposite_lane_cannot_acknowledge(self):
        record = copy.deepcopy(self.data)
        for k, row_index in enumerate((1, 4)):
            lines = record["logs"][k].splitlines()
            row = json.loads(lines[row_index])
            row[8], row[14], row[15] = 1, 1, 8
            lines[row_index] = e.encode(row)
            record["logs"][k] = "\n".join(lines)
        with self.assertRaisesRegex(ValueError, "unexplained"):
            c.replay(record)

    def test_budget(self):
        sample = [[123, 80, 60]]*2
        with self.assertRaises(ValueError):
            c.memory([[1000, sample], [5000, sample]], 2, 2)
        with self.assertRaises(ValueError):
            c.memory([[2000, [[123, 256 << 20, 60]]*2]], 2, 2)
