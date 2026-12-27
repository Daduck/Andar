"""4g pairing, conservative noise and release isolation."""
import copy
import unittest

from . import evidence as e, language


def fixture():
    rows = []
    for stage, pair, side, engine in language.schedule():
        values = dict.fromkeys(language.METRICS, 100)
        values.update(file_bytes=82000, scan_seconds=1, cpu_seconds=1,
                      requests_per_second=110 if engine == "blood" else 100)
        rows.append(dict(values=values, engine=engine, stage=stage, pair=pair,
                         side=side, slots=4047, bytes=33548911))
    return rows


class Native(unittest.TestCase):
    def test_controls(self):
        rows = fixture()
        scores = language.summarize(rows, "mixed", 1)["scores"]
        self.assertEqual(scores["requests_per_second"]["median"], 10)
        self.assertEqual(scores["requests_per_second"]["outcome"], "improved")
        for r in rows:
            if r["stage"] == 1 and r["side"] == 1:
                r["values"]["requests_per_second"] = 121
        s = language.summarize(rows, "mixed", 1)["scores"]["requests_per_second"]
        self.assertEqual(s["outcome"], "inconclusive")
        self.assertEqual(s["tolerance"], 10)

    def test_invalid(self):
        original = fixture()
        for key, value in (("engine", "blood"), ("slots", 4048), ("pair", 2), ("side", 1)):
            rows = copy.deepcopy(original)
            rows[0][key] = value
            with self.assertRaises(e.Invalid):
                language.summarize(rows, "mixed", 1)
        for key, value in (("file_bytes", 90200), ("cpu_seconds", float("nan")),
                           ("peak_rss_bytes", 3 << 30), ("scan_seconds", None)):
            rows = copy.deepcopy(original)
            rows[0]["values"][key] = value
            with self.assertRaises(e.Invalid):
                language.summarize(rows, "mixed", 1)
