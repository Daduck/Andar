import unittest

from . import adaptive as a


class AdaptiveTests(unittest.TestCase):
    def test_tiny_and_identity(self):
        for case in a.CASES:
            rows, copies = a.tiny(case, 55, "Lru", 7, 18)
            self.assertLessEqual(copies, 7)
            for t in rows:
                self.assertEqual(t["source"], t["writes"])
                self.assertEqual(t["requests"], t["hits"]+t["fills"])
        with self.assertRaises(ValueError):
            a.parse(["invalid"])

    def test_split_charge(self):
        self.assertEqual(a.capacity(5, 9), (7, 18))
        for m, d in a.BUDGETS:
            ram, disk = a.capacity(m, d)
            payload = (ram+disk)*524288
            extra = (ram*224+disk*96)*64+ram*128+2**20
            self.assertLessEqual(payload+extra, (m+d)*2**20)
            self.assertGreater(payload+extra+524288+224*64+128, (m+d)*2**20)

    def test_cost_order(self):
        row = dict(source=2, reads=4, writes=2)
        self.assertEqual(a.cost(row, 1), 4)
        self.assertEqual(a.cost(row, 4), 7)
