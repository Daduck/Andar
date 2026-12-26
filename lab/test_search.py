from unittest import TestCase
from . import search_plan as plan


class Selection(TestCase):
    def test_choices_depend_on_observed_score(self):
        for scores, parent in [((2, 1, 0), "w16t4"), ((1, 3, 0), "q8")]:
            past = dict(zip(plan.SPACE, scores))
            name, actual, _ = plan.choose("adaptive", past)
            self.assertEqual(parent, actual)
            self.assertEqual(parent[0], name[0])
            self.assertEqual(plan.choose("fixed", past)[0], "q2")

    def test_exploration_and_exhaustion(self):
        past = {}
        for i in range(len(plan.SPACE)):
            name, parent, why = plan.choose("adaptive", past)
            if i % 3 == 2:
                self.assertEqual(why, "explore")
            self.assertNotIn(name, past)
            if parent:
                self.assertIn(parent, past)
            past[name] = i
        self.assertEqual(set(past), set(plan.SPACE))
        self.assertTrue(all(w != "order-32" for w, _ in plan.CELLS))

    def test_worst_can_outweigh_mixed(self):
        def rows(n):
            return {f"{w}/{k}": dict(source_bytes=n, policy="lru", slots=1, cache_bytes=8192)
                    for w, k in plan.CELLS}
        sample = rows(80)
        sample["repeat/32768"]["source_bytes"] = 200
        result = plan.evaluate(sample, dict(lru=rows(100), clock=rows(101)))
        self.assertGreater(result["mean"], 0)
        self.assertLess(result["score"], 0)
        self.assertEqual(result["worst"], -100)
