import unittest

from . import handles as h


class HandleTests(unittest.TestCase):
    def test_scattered_boundaries_and_retained_handles(self):
        self.assertEqual(h.recount(16, 0, 42, 0), (285, 285))
        self.assertEqual(h.recount(16, 0, 42, 64), (285, 2))
        self.assertEqual(h.recount(1, 1, 42, 64), (512, 0))
        self.assertEqual(h.recount(1, 1, 42, 8), (512, 446))

    def test_sign_and_calibration_order(self):
        self.assertEqual(h.change(200, 300), -50)
        self.assertEqual(h.change(200, 300, -1), 50)
        for lines in [[], ["copy 1 4", "1 1 0 42 cal 1 10 512 0 [0] [0]"]]:
            with self.assertRaises(ValueError):
                h.audit(iter(lines))
