import unittest

from . import contention, handles


class ContentionTests(unittest.TestCase):
    def test_fifo_collisions_and_crossings(self):
        self.assertEqual(handles.recount(16, 1, 48, 8), (282, 254))
        self.assertEqual(handles.recount(16, 1, 48, 8, 2), (282, 0))

    def test_reject_missed_opens_and_swapped_arm(self):
        def read(arm, opened, calls=282, duration=100000):
            line = f"1 16 1 48 8 {arm} {duration} {calls} {opened} {[1]*8} {list(range(256))}"
            return contention.sample(line, (16, 1, 1, 8), 48, "8", "t2-8")

        row = read("t2-8", 0)
        self.assertEqual((row["p50"], row["p95"], row["p99"]), (128, 243, 253))
        for args in [("t1-8", 0), ("t2-8", 254), ("t2-8", 0, 281), ("t2-8", 0, 282, 500)]:
            with self.assertRaises(ValueError):
                read(*args)
