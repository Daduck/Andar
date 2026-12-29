import unittest

from . import evidence, visibility


class VisibilityTests(unittest.TestCase):
    def test_multiple_plans(self):
        raw = b'\n[1,2,3]\n[\n {"Plan": {}}\n]\n'
        self.assertEqual(list(visibility.documents(raw)), [[1, 2, 3], [{"Plan": {}}]])

    def test_reject_reset_or_absent_counter(self):
        self.assertEqual(visibility.delta([4, 5, 6], [5, 6, 8]), [1, 1, 2])
        for end in ([0, 5, 6], [None, 5, 6], [4, 5]):
            with self.assertRaises(evidence.Invalid):
                visibility.delta([4, 5, 6], end)
