import unittest

from . import scheduled as s


class ScheduledTests(unittest.TestCase):
    def test_deadlines_and_mix(self):
        for depth in s.DEPTHS:
            for mode in s.MODES:
                stream = [s.request(i, depth, 10, 811, mode) for i in range(s.COUNT)]
                self.assertEqual(set(x for x, _, _ in stream), set(range(depth)))
                self.assertEqual(sum(w for _, _, w in stream), 17408)
                self.assertEqual(stream[31][1], 0 if mode == "burst" else 310)
                self.assertEqual(stream[32][1], 320)

    def test_release_on_tie(self):
        row = s.model(1, 1, 18, 811, "steady", "fixed", [16]*s.COUNT)
        self.assertEqual((row["refused"], row["peak_ranges"], row["drain_us"]), (0, 1, 18))

    def test_burst_and_floor(self):
        for policy in s.POLICIES:
            row = s.model(16, 1, 500, 811, "burst", policy, [16]*s.COUNT)
            self.assertEqual(row["refused"], 30*64 if policy == "fixed" else 0)
            self.assertEqual(row["lost"], row["refused"]*16)
        free = s.model(16, 1, 2, 811, "skew", "exact")
        floor = s.model(16, 1, 2, 811, "skew", "protected")
        self.assertNotEqual(free["lost"], floor["lost"])

    def test_rank(self):
        def choose(a, b):
            return s.select([dict(case=[p], lost=n, worst_ppm=w)
                             for p, (n, w) in zip(s.POLICIES[1:], (a, b))])
        self.assertEqual(choose((1, 2), (1, 2)), "exact")
        self.assertEqual(choose((1, 2), (1, 3)), "protected")
        self.assertEqual(choose((0, 0), (1, 3)), "exact")
