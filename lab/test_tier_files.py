import unittest

from . import tier_files as f


class FileReplay(unittest.TestCase):
    def test_exact_matrix(self):
        rows = [f.HEADER]
        for row in f.expected(8):
            rows.append(list(map(str, [*row, {"direct": 0, "ram": 7200000, "tier": 7600000}[row[2]]])))
        self.assertEqual(f.verify(iter(rows), 8)["rows"], 75)
        for bad in (rows[:-1], rows+[rows[-1]], rows[:3]+[rows[4]]+rows[4:]):
            with self.assertRaises(ValueError):
                f.verify(iter(bad), 8)
        for index in range(3, 11):
            old = rows[3][index]
            rows[3][index] = "999999999"
            with self.assertRaises(ValueError):
                f.verify(iter(rows), 8)
            rows[3][index] = old
