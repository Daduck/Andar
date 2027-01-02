import unittest

from . import contention, handles


class ContentionTests(unittest.TestCase):
    def test_long_schedule_order_and_veto(self):
        def rows():
            for seed in range(66, 72):
                calls, _ = handles.recount(16, 1, seed, 64, 2, count=2048)
                for label in (["stripe", "stripe"] if seed == 66 else
                              ["stripe", "chunks"] if seed % 2 else ["chunks", "stripe"]):
                    ns = 90 if label == "chunks" else 100
                    elapsed = 30000 if label == "chunks" else 20000
                    yield f"16 16 1 {seed} {label} 2-64 {elapsed} {calls} 0 {[0]*8} {[ns]*2048}"

        samples = list(rows())
        result = contention.schedule(iter(samples))
        self.assertEqual(result["verdict"], "gain")
        self.assertEqual(result["losses"], ["qps"])
        self.assertFalse(result["eligible"])
        samples[2:4] = reversed(samples[2:4])
        with self.assertRaises(ValueError):
            contention.schedule(iter(samples))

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
