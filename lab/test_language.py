"""4g pairing, conservative noise and release isolation."""
import copy
import unittest
import sqlite3
import tempfile
from pathlib import Path
from contextlib import closing

from . import evidence as e, language, public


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

    def test_private_projection(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            with closing(sqlite3.connect(root / "history.sqlite")) as db:
                db.execute("CREATE TABLE native(seq INTEGER PRIMARY KEY, data TEXT NOT NULL)")
                meta = dict(study="diagnostic", rust="1.101.0", blood="0.0.25",
                            host="a"*64, implementation="b"*64, bench="c"*64, candidate="d"*64,
                            oracle="e"*64, start=1, budget=300)
                pre = dict(policy="weigh-3", slots=4047, workload="mixed", depth=4,
                           cache_bytes=33548911, overlap=4, input_sha256="f"*64, order_sha256="0"*64)
                db.execute("INSERT INTO native VALUES(0,?)", (e.encode(meta),))
                for i, row in enumerate(fixture(), 1):
                    row.update(binding=e.digest(meta), workload="mixed", depth=4,
                               utc=i, preflight=pre, overlap=4, member="1"*64)
                    if i == 30:
                        partial = language.project(db)
                        self.assertEqual((partial["pending"], partial["completed"]), (29, []))
                    db.execute("INSERT INTO native VALUES(?,?)", (i, e.encode(row)))
                db.commit()
                view = public.snapshot([root])["native"][0]
                self.assertEqual((view["host"], view["pin"], len(view["completed"])), (1, 1, 1))
                self.assertNotIn("a"*64, e.encode(view))
                self.assertNotIn("b"*64, e.encode(view))
                for key, value in (("binding", "0"*64), ("utc", 302), ("member", "invalid")):
                    db.execute("UPDATE native SET data=? WHERE seq=30", (e.encode(dict(row, **{key: value})),))
                    with self.assertRaises(e.Invalid):
                        language.project(db)

    def test_original_windows_sources(self):
        self.assertEqual(language.source_group("c8430e1f08d3361011344bd4f8dd5e3d55b53166a6adcf4ecb037b810cad24e0"),
                         "0c6cfbff39af1a0fe951851525d54f80d01ef49c5f8e7fa0425b6def51f6af61")
        self.assertEqual(language.source_group("0"*64), "0"*64)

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
