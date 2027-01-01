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

class MatrixTests(unittest.TestCase):
    def test_clock_binding(self):
        from .restart_matrix import frequencies
        self.assertEqual(frequencies("id clear\nx clear", "id 3450,3500\nx unknown"), [[3450, 3500], None])
        for bad in ("", "other 4400", "id -2", "id 3500\nx unknown"):
            with self.assertRaises(ValueError):
                frequencies("id clear", bad)

    def test_frozen_validation(self):
        from unittest.mock import patch
        from .restart_matrix import combine
        reports = [dict(record(i, 2), reference=i, nonce=str(i), build=1, generation=i,
                        unit=dict(study=r.STUDY, guest=1, boot=i)) for i in range(1, 7)]
        decision = r.choice(reports[:4])
        for row in reports[4:]:
            row["decision"] = decision
        with patch("lab.restart_matrix.summarize", return_value={}):
            self.assertTrue(combine(reports, reports, decision)["stable"])
            self.assertNotIn("stable", combine(reports[:4], reports[:4]))
            reports[-1]["cold"][-1]["stable"] = False
            self.assertFalse(combine(reports, reports, decision)["stable"])
            with self.assertRaises(ValueError):
                combine(reports, reports, dict(decision, arm="B"))
            reports[0]["unit"]["boot"] = 2
            with self.assertRaises(ValueError):
                combine(reports, reports, decision)

    def test_refusals_never_return_a_choice(self):
        from .restart_matrix import stopped_history
        identities = [dict(nonce=str(i), reference=i, build=1,
                           unit=dict(study=r.STUDY, guest=1, boot=i)) for i in (1, 2)]
        rows = [dict(number=1, attempt=i, stop={"state": "busy"}) for i in (1, 2)]
        report = stopped_history([], identities, rows)
        self.assertNotIn("choice", report)
        self.assertNotIn("stable", report)
        with self.assertRaises(ValueError):
            stopped_history([], identities, rows[:1])
        with self.assertRaises(ValueError):
            stopped_history([], identities*2, rows)
