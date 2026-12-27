import unittest

from . import protection as p


class Search(unittest.TestCase):
    def test_equal_counts_and_feedback(self):
        for seed in p.SEEDS:
            for arm in p.ARMS:
                ranks = {}
                for _ in range(6):
                    name = p.propose(arm, seed, ranks)
                    self.assertIn(name, p.SPACE)
                    self.assertNotIn(name, ranks)
                    ranks[name] = (name.startswith("shield"),)
                if arm == "adaptive":
                    self.assertEqual(list(ranks)[:3], p.SPACE[3:6])
                    self.assertTrue(list(ranks)[3].startswith("pace-"))
                if arm == "fixed":
                    self.assertEqual(list(ranks), p.SPACE[:6])
