import unittest
from unittest.mock import patch

from . import object_model as m


class ModelTests(unittest.TestCase):
    def run_model(self, points=(), scans=(), arm=m.POINT, **settings):
        return m.Model(m.Profile(**settings), 51001, arm).run(points, scans)

    def test_exact_timeline_and_page_identity(self):
        points = [(0, (0, 0, 0)), (1, (0, 0, 0)), (2, (1, 0, 0)), (30000, (0, 0, 0))]
        r = self.run_model(points, [(0, (0, 1, 0))], depth=1)
        self.assertEqual((r.gets, r.followers, r.transferred), (3, 1, 3*m.PAGE))
        self.assertEqual(sorted(a.finish for a in r.answers[0]), [25173, 25173, 30050, 75519])
        self.assertEqual(r.answers[1][0].finish, 50346)
        self.assertEqual(r.queue_us, 25173+50346-2)
        self.assertEqual(m.price(r.gets, r.transferred), 3240)

    def test_link_serialization_and_aligned_overfetch(self):
        scans = [(0, (7, 1, i)) for i in (0, 15, 16)]
        r = self.run_model(scans=scans, arm=m.RANGE)
        self.assertEqual((r.gets, r.useful, r.transferred), (2, 3*m.PAGE, 32*m.PAGE))
        self.assertEqual(r.link_wait_us, 1954)
        self.assertEqual(r.answers[1][-1].finish, 28958)
        bypass = self.run_model(scans=scans, arm=m.BYPASS)
        self.assertFalse(bypass.cache)

    def test_every_failure_releases_followers_without_poisoning(self):
        points = [(0, (2, 0, 1)), (10, (2, 0, 1))]
        for error, size in zip(m.FAULTS, (0, 4096, 8192, 0, 8192)):
            with self.subTest(error=error), patch.object(m, "fault", return_value=error):
                r = self.run_model(points)
                self.assertEqual((r.gets, r.retries, r.transferred), (2, 1, 2*size))
                self.assertFalse(r.cache or r.pending or r.useful)
                self.assertEqual([a.ok for a in r.answers[0]], [False, False])
                if error == "delayed":
                    self.assertEqual(r.answers[0][0].finish, 2*m.DEADLINE)
        with patch.object(m, "fault", side_effect=["corrupt", None]):
            r = self.run_model(points)
            self.assertEqual((r.useful, r.transferred, len(r.cache)), (8192, 16384, 1))
            self.assertTrue(all(a.ok for a in r.answers[0]))

    def test_preference_has_a_report_turn(self):
        points = [(0, (0, 0, i)) for i in range(20)]
        r = self.run_model(points, [(0, (5, 1, 0))], arm=m.PREFER, depth=1)
        self.assertEqual(sum(a.finish < r.answers[1][0].finish for a in r.answers[0]), 8)

    def test_sleeper_and_rotation(self):
        p = m.Profile(databases=1000)
        points = list(m.lookups(p, 51001))
        self.assertEqual(len(points), 43000)
        self.assertEqual(len({k[0] for _, k in points}), 1000)
        self.assertFalse(any(k[0] == 4 and m.SECOND <= t < 19*m.SECOND for t, k in points))
        self.assertEqual(next(m.report(p, 51002))[1], (6, 1, 0))
        self.assertEqual(m.mix(42), 13679457532755275413)
