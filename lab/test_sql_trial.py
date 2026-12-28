import unittest

from . import sql_trial as t


class TrialTests(unittest.TestCase):
    def test_reads_require_distinct_evidence(self):
        for reads, block, refaults, label in [
            (0, 0, 0, "resident"), (60, 0, 0, "cached"),
            (60, None, 0, "unknown"), (60, 819200, 0, "unknown"),
            (60, 819200, 7, "pressure"), (60, 0, 7, "unknown")
        ]:
            sql = dict(history_hits=100-reads, history_reads=reads)
            self.assertEqual(t.classify(100, sql, dict(rbytes=block, workingset_refault_file=refaults)), label)

    def test_count_lag_once_and_separate_completion(self):
        rows = t.parse_transactions(["0 1 8000 0 11 1000 5500", "0 2 500 0 11 2500 400"], 10000000, 1)
        first = t.interval(rows, 0, 1)
        self.assertEqual((first["p99"], first["done"], first["offered"], first["lagged"]), (8000, 0, 1, 1))
        self.assertEqual(t.interval(rows, 1, 2)["done"], 2)

    def test_reject_gap_and_unavailable_clients(self):
        for lines in [["0 2 50 0 0 50 1"], ["0 1 50 0 0 50 100"], ["0 1 failed 0 0 50 0"]]:
            with self.assertRaises(ValueError):
                t.parse_transactions(lines, 0, 1)
        with self.assertRaises(ValueError):
            t.parse_transactions(["0 1 30 0 0 50 1"], 0, 2)

    def test_setting_changes_are_isolated(self):
        base = t.parameters("pressure", 8, 1, "fixed")
        for label, key in [("ram", "CAP"), ("buffers", "BUFFERS"),
                           ("serial_io", "CONCURRENCY"), ("light", "OBSERVE")]:
            variant = t.parameters("pressure", 8, 1, "fixed", label)
            self.assertEqual([k for k in base if base[k] != variant[k]], [key])
