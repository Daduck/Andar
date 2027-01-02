import unittest

from . import adaptive as a, adaptive_files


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

    def test_repeated_shard(self):
        for slots in (145, 245, 255):
            row = {r: adaptive_files.expected(3, r, slots) for r in a.RULES}
            self.assertEqual(row["Lru"]["reads"], 256*64)
            self.assertEqual(row["Second"], row["Adaptive"])
            self.assertEqual(row["Adaptive"]["source"], row["Bypass"]["source"])
            self.assertEqual(row["Bypass"]["writes"], 32*64)
            self.assertEqual(sum(r["writes"] for r in row.values()), 448*128)

    def test_losses_preserve_the_mixed_reference_and_distinct_budgets(self):
        # Bypass wins rotation only. LRU wins overall. Exact 5% is allowed.
        data = {}
        for m, d in a.BUDGETS:
            for case in a.CASES:
                for seed in range(55, 60):
                    for rule in a.RULES:
                        source = 100
                        if rule == "Bypass":
                            source = 90 if case == "rotate" else 110
                        if rule == "Adaptive" and case == "rotate":
                            source = 105 if seed != 59 else 106
                        data[m, d, case, seed, rule] = dict(source=source, writes=0, reads=0,
                            unused=0, point_source=0, tenants=[dict(point_source=0)])
        result = a.losses(data)
        self.assertEqual(result["reference"], {"Lru":32})
        self.assertEqual(result["cases"]["rotate"]["over_limit"], 32)
        self.assertEqual(result["cases"]["once"]["cost"], 0)
        self.assertEqual(result["point_veto"], 0)
        for key, row in data.items():
            if key[-1] == "Adaptive" and key[2] == "rotate":
                row["source"] = 105
        self.assertEqual(a.losses(data)["over_limit"], 0)

    def test_rotation_keeps_point_and_other_case_vetoes(self):
        data = {}
        for case in a.CASES:
            for seed in range(61, 66):
                for rule in ("Adaptive", "Second"):
                    shorter = case == "rotate" and rule == "Second"
                    extra = case == "once" and rule == "Second"
                    data[128, 0, case, seed, rule] = dict(source=90 if shorter else 110 if extra else 100,
                        writes=0, reads=0, unused=0 if shorter else 1, tenants=[dict(point_source=int(extra))])
        row = a.rotation_score(data, 128, 0, 4)
        self.assertTrue(row["supports"])
        self.assertEqual((row["terminal_delta"], row["gain"], row["worst"], row["more_point_misses"]),
                         (-5, 10, 10, 5))

    def test_cost_order(self):
        row = dict(source=2, reads=4, writes=2)
        self.assertEqual(a.cost(row, 1), 4)
        self.assertEqual(a.cost(row, 4), 7)
