"""Check sign, simultaneous occupancy, clock boundaries and redaction."""
import sqlite3
import unittest

from . import evidence as e, scale_audit as audit, scale_plan as plan, scale_view as view


class Audit(unittest.TestCase):
    def test_matched(self):
        spans = {}
        cursor = 0
        for b in plan.blocks():
            size = len(dict(b))
            for j, (_, cfg) in enumerate(b):
                a = cursor + j//size
                spans[cfg["campaign"]] = (a, a+1)
            cursor += 6//size
        end, result = audit.matched(spans, 0)
        self.assertEqual(end, cursor)
        self.assertEqual([d["median"] for d in result["deltas"]], [100, 50, 200])
        spans["scale-b0-3-1"] = (cursor, cursor+1)
        spans["scale-b0-3-4"] = (cursor+1, cursor+2)
        with self.assertRaises(e.Invalid):
            audit.matched(spans, 0)

    def test_contact_and_drain(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("CREATE TABLE contacts(at,alias,state); CREATE TABLE overhead(at,operation,seconds);")
        start = 100
        cutoff = start+plan.WINDOW
        spans, campaigns = {}, {}
        labels = {alias: str(i) for i, alias in enumerate(plan.HOSTS)}
        for i, alias in enumerate(plan.HOSTS):
            db.executemany("INSERT INTO contacts VALUES(?,?,'active')",
                           [(t, alias) for t in range(start, cutoff, 120)])
            name = f"scale-w3-{i}"
            spans[name] = (start+i, cutoff+i)
            campaigns[name] = dict(machine=alias, seconds=100, controls=dict(common=20))
        w = dict(start=start, size=3, drained=cutoff+2)
        summary = audit.window(db, w, spans, campaigns)
        self.assertEqual((summary["prefix"], summary["completed"], summary["drain"]), (1, 1, 2))
        projection = view.arm(db, 3, start, cutoff+2, labels,
                              {n: (*s, campaigns[n]["machine"]) for n, s in spans.items()})
        self.assertEqual(projection["drain"], 2)
        self.assertNotIn("north", e.encode(projection))
        db.execute("DELETE FROM contacts WHERE alias='west' AND at=?", (start+120,))
        with self.assertRaises(e.Invalid):
            audit.window(db, w, spans, campaigns)
