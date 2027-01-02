import unittest

from . import prefix_join as j


class PrefixTests(unittest.TestCase):
    def test_terminal_orders_and_refusals(self):
        key = ("worker", "partial", 1, 2, 0, 7, 9, 3, 10, 0, 5, 16, 2, 1)
        match = (1, 0, "match", key)
        terminal = (1, 0, "terminal", key)
        self.assertEqual(j.join(1, [key], [terminal, match]), 1)
        self.assertEqual(j.join(1, [key], [match, terminal]), 1)
        for bad in ([match], [terminal], [match, terminal, match],
                    [match, (1, 0, "invalidate", key), terminal],
                    [terminal, (2, 0, "match", key)]):
            with self.assertRaises(ValueError):
                j.join(1, [key], bad)
        # Reused PID, handle or block cannot override other identity parts.
        for i in range(len(key)):
            other = key[:i]+(99,)+key[i+1:]
            with self.subTest(field=i), self.assertRaises(ValueError):
                j.join(1, [key], [terminal, (1, 0, "match", other)])
            self.assertNotEqual(j.fixture([key]), j.fixture([other]))
