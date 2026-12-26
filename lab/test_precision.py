from unittest import TestCase
from . import precision, search_plan as plan, evidence as e


def pairs(delta):
    a = dict(A=dict(p99_ns=100, requests_per_second=100))
    b = dict(A=dict(p99_ns=100+delta, requests_per_second=100+delta))
    return [dict(reference=a, candidate=b)] * 5


class Precision(TestCase):
    def test_selection_and_unresolved_fallback(self):
        for scores, expected in [([1, 0, 0], 1), ([4, 3, 0], 4), ([8, 7, 6], 16)]:
            groups = {n: pairs(d) for n, d in zip(precision.LENGTHS, scores)}
            self.assertEqual(precision.choose(groups), expected)
        self.assertIsNone(precision.load_between(None, None))
        self.assertEqual(precision.load_between((40, 100), (50, 150)), 20)

    def test_rotation_and_extension(self):
        for delta, count in [(0, 15), (5, 27)]:
            path = precision.ladder({}, 1, False)
            self.assertEqual(next(path)["stage"], "preflight")
            job = path.send({})
            jobs = []
            while True:
                jobs.append(job)
                try:
                    job = path.send(pairs(delta)[0])
                except StopIteration:
                    break
            self.assertEqual(len(jobs), count)
            self.assertEqual([j["epochs"] for j in jobs[:6]], [1, 4, 16, 4, 16, 1])

    def test_fresh_epochs_match_serial_counts(self):
        job = dict(depth=1, seed=42, stage="precision", workload="mixed", epochs=4, reference="lru")
        row = dict(A=dict(file_reads=4), B=dict(file_reads=8), cache_bytes=12345, slots=1)
        screens = {"lru": {"mixed/32768": dict(a_misses=1, b_misses=2, cache_bytes=12345, slots=1)}}
        plan.verify_serial(job, dict(reference=row), screens)
        row["B"]["file_reads"] = 2
        with self.assertRaises(e.Invalid):
            plan.verify_serial(job, dict(reference=row), screens)
