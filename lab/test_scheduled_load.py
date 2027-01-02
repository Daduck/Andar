import unittest

from . import scheduled_load as load


class ReplayTests(unittest.TestCase):
    def setUp(self):
        self.case = ("pair", 1, 2, 50, 901, "steady", "exact")
        rows = ["pool 16 8248 140000", "producer 0 102400000 0 1"]
        lanes = [["consumer 0 0 1"], ["consumer 1 0 1"]]
        for i in range(load.COUNT):
            _, due, n = load.request(i, 1, 50, 901, 'steady')
            t = due*1000
            rows.append(f"offer {i} {t} {n} {t} {t+1} {t+2} 1 {n} {n} 0 0")
            lanes[i%2].append(f"match {i} {t+3} {t+4}")
        self.text = "\n".join(rows+lanes[0]+lanes[1])

    def read(self, text):
        return load.replay(self.case, text, 12 << 20)

    def test_deadlines(self):
        result = self.read(self.text)
        self.assertTrue(result["within"])
        self.assertEqual(result["scheduled_ns"], [4]*3)
        self.assertEqual(result["reserve_ns"], [1]*3)
        self.assertEqual(result["width_matches"], [128]*16)
        self.assertFalse(self.read(self.text.replace("102400000", "120000000"))["within"])

    def test_corruption(self):
        for old, new in (("offer 0 0", "offer 0 1"), ("match 0 ", "match 2 "),
                         ("match 0 3", "match 0 1"), ("1 6 6 0 0", "1 6 6 1 0"),
                         ("offer 1 ", "offer 2 "), ("pool 16", "pool 513")):
            with self.subTest(old=old), self.assertRaises(ValueError):
                self.read(self.text.replace(old, new, 1))
        with self.assertRaises(ValueError):
            self.read(self.text+"\nextra")

    def test_verdict_excludes_stress_and_rejects_noise_and_loss(self):
        rows = [dict(case=c, within=c[0] != "stress", pages_s=120 if c[-1] == "check" else 100,
                     scheduled_ns=[10]*3, offered=[100], service=[100]) for c in load.schedule()]
        def verdict():
            result = load.decision(rows)
            return result["normal"], result["results"][0]["metrics"]["pages_s"]["verdict"]
        self.assertEqual(verdict(), (True, "improvement"))
        rows[3]["scheduled_ns"][2] = 15
        self.assertEqual(verdict(), (True, "inconclusive"))
        rows[3]["scheduled_ns"][2] = 10
        rows[4]["within"] = False
        self.assertEqual(verdict(), (False, "inconclusive"))
        with self.assertRaises(ValueError):
            load.decision(rows[:-1])

    def test_registered_counts(self):
        cases = list(load.schedule())
        self.assertEqual(len(cases), 73)
        self.assertEqual(sum(r[0]=="pair" and r[-1]=="exact" for r in cases), 15)
