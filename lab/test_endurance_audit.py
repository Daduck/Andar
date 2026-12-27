"""Synthetic accounting checks. No qualification inputs or timings executed."""
from contextlib import closing
import sqlite3
import unittest

from . import endurance as plan, endurance_audit as audit, endurance_view as view, evidence as e


def projected(cfg, host):
    attempts = []
    for job in plan.jobs(cfg, "stub"):
        row = dict(stage=job["stage"], first=job["candidate_first"], panel=job["panel"],
                   depth=job["depth"], seconds=1, state="accepted", decision="control guardrails met",
                   candidate=job["variant"], reference="lru",
                   scores=[dict(metric=m, median=10, low=9, high=11, tolerance=1, outcome="improved")
                           for m in view.METRICS])
        attempts.append(row)
    return view.compact(dict(alias=cfg["campaign"], attempts=attempts, total=len(attempts),
                             seconds=len(attempts), machine=host, state="finished"))


class Accounting(unittest.TestCase):
    def test_duplicates_and_overlap(self):
        times = {}
        campaigns = []
        cursor = 0
        for block in plan.blocks():
            for _, cfg in block:
                name = cfg["campaign"]
                campaigns.append(dict(name=name))
                times[name] = (cursor, cursor+2)
                if cfg["purpose"] == "solo":
                    cursor += 2
            cursor += 3
        self.assertEqual(view.coverage(campaigns)[-1]["unique"], 10)
        self.assertEqual(audit.matched(times)[1]["median"], 100)
        times["dual-0-1"] = (times["dual-0-0"][1], times["dual-0-0"][1]+1)
        with self.assertRaisesRegex(e.Invalid, "overlap"):
            audit.matched(times)

    def test_contact_and_sleep(self):
        with closing(sqlite3.connect(":memory:")) as db:
            db.execute("CREATE TABLE contacts(at REAL,alias TEXT,state TEXT)")
            db.executemany("INSERT INTO contacts VALUES(?,'north',?)",
                           [(30, "idle"), (60, "active"), (120, "paused"), (200, "active")])
            self.assertEqual(view.gaps(db, "north", 0, 240), dict(contacts=3, gap=140))
            self.assertEqual(view.gaps(db, "south", 0, 240), dict(contacts=0, gap=240))
            db.execute("INSERT INTO contacts VALUES(100,'north','idle')")
            with self.assertRaisesRegex(e.Invalid, "clock"):
                view.gaps(db, "north", 0, 240)

    def test_local_costs_and_disagreement(self):
        campaigns, spans = [], {}
        for host, cfg in plan.schedule():
            if cfg["purpose"] in ("solo", "dual"):
                continue
            n = cfg["campaign"]
            if n == "probe-2":
                break
            host = host or plan.HOSTS[int(n[-1])]
            campaigns.append(projected(cfg, host))
            i = len(spans)//2
            spans[n] = (1350*i, 1350*(i+1))
        report = audit.analysis(campaigns, spans, 0, plan.WINDOW)
        self.assertEqual((report["unique"], report["repeats"]), (17, 15))
        self.assertEqual(report["controls"]["north"], dict(common=32, dedicated=96, saving=64))
        self.assertTrue(all(c["qualified"] for c in report["candidates"].values()))
        campaigns[0]["results"][0]["metrics"]["A_p99_ns"]["outcome"] = "inconclusive"
        campaigns[0]["results"][0]["decision"] = "inconclusive"
        changed = audit.analysis(campaigns, spans, 0, plan.WINDOW)
        self.assertEqual(changed["changes"], 1)
        self.assertFalse(changed["candidates"][plan.FINALISTS[0]]["qualified"])
        with self.assertRaisesRegex(e.Invalid, "empty queue"):
            audit.analysis(campaigns[:-2] + [dict(campaigns[-1], name="probe-1")],
                           dict(spans, **{"probe-1": (20250, 21000)}), 0, plan.WINDOW)
