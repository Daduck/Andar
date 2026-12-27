import unittest

from . import endurance, evidence, history, paired, protection as p


class Search(unittest.TestCase):
    def test_frozen_panels_and_bounded_receipts(self):
        plan = list(endurance.schedule())
        self.assertEqual(len(plan), len(endurance.definitions()))
        exposed = set()
        for host, cfg in plan:
            history.validate(cfg)
            with self.assertRaises(evidence.Invalid):
                history.validate(dict(cfg, seeds=[42]))
            jobs = list(paired.jobs(cfg, "input"))
            self.assertLessEqual(len(jobs), cfg["limits"]["trials"])
            if cfg["purpose"] != "confirmation":
                exposed.update(cfg["seeds"])
            for depth in cfg["depths"]:
                for panel, candidates in endurance.panels(cfg, depth):
                    group = [j for j in jobs if j["panel"] == panel and j["depth"] == depth]
                    self.assertEqual(sum(j["stage"] == "noise" for j in group), 5)
                    for name in candidates:
                        self.assertEqual([j["candidate_first"] for j in group
                                          if j["variant"] == name and j["stage"] == "comparison"],
                                         [False, True, False, True, False])
        self.assertTrue(exposed.isdisjoint(endurance.CONFIRM.values()))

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
