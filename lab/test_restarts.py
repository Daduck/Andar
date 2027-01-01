import unittest

from . import restarts as r


def record(index, drift, failed=0):
    rows = [dict(drift=value, stable=value <= 5) for value in [drift]+[6]*failed+[0]*(5-failed)]
    return dict(number=index, arm="ABBAAA"[index-1], cold=rows, stream=rows[:1])


class RestartTests(unittest.TestCase):
    def test_select_then_hold_out(self):
        rows = [record(i+1, x) for i, x in enumerate([8, 2, 4, 7])]
        self.assertEqual(r.choice(rows)["arm"], "B")
        rows[1] = record(2, 2, 3)
        self.assertEqual(r.choice(rows)["arm"], "A")
        with self.assertRaises(ValueError):
            r.choice(rows[1:])
        self.assertTrue(r.qualifies([record(5, 5), record(6, 4)]))
        self.assertFalse(r.qualifies([record(5, 5), record(6, 2, 1)]))
        self.assertFalse(r.pair(dict(us=100), dict(us=94))["stable"])
        self.assertTrue(r.pair(dict(us=100), dict(us=105))["stable"])

    def test_restart_assignment(self):
        line = "cold-0-0 B 1800000000.100000 1800000002.101000"
        self.assertEqual(r.intervention(line, "cold-0-0", "B"), 2001000)
        for bad in (line.replace(" B ", " A "), line.replace("0-0", "1-0"),
                    line.replace("2.101", "1.101"), line.replace("2.101", "6.101")):
            with self.assertRaises(ValueError):
                r.intervention(bad, "cold-0-0", "B")
