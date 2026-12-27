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

    def test_records_are_local_and_include_tail(self):
        names = ["first", "noise", "worse", "other", "gain"]
        spans = {name: (t-1, t) for name, t in zip(names, (12, 14, 17, 22, 24), strict=True)}
        campaigns = {}
        for name, median in zip(names, (10, 99, 9, 3, 11), strict=True):
            score = dict(outcome="inconclusive" if name == "noise" else "improved", median=median)
            result = dict(panel="common", depth=16, reference="lru", metrics=dict(file_bytes=score))
            campaigns[name] = dict(machine="west" if name == "other" else "north", purpose="probe",
                                   workload="mixed", results=[result, result])
        p = audit.progress(names[::-1], spans, campaigns, 10, 30, "file_bytes")
        self.assertEqual(p, dict(first_seconds=2, record_receipts=3, longest_gap_seconds=10,
                                 trailing_gap_seconds=6))
        none = audit.progress(["noise"], spans, campaigns, 10, 30, "file_bytes")
        self.assertIsNone(none["first_seconds"])
        self.assertEqual(none["longest_gap_seconds"], 20)

    def test_accounting_excludes_drain_and_repeat(self):
        db = sqlite3.connect(":memory:")
        self.addCleanup(db.close)
        db.executescript("""
            CREATE TABLE starts(at);
            CREATE TABLE overhead(at,operation,seconds);
            INSERT INTO starts VALUES(1),(15);
            INSERT INTO overhead VALUES(15,'submit',0.5),(30010.1,'submit',0.25);
        """)
        data = dict(cpu=34, peak=345, members=dict(reference=dict(cpu_seconds=2),
                                                  candidate=dict(cpu_seconds=1)))
        costs = audit.resources([dict(state="accepted", payload=data),
                                 dict(state="finished", payload=dict(size=456))])
        spans = {"scale-w3-0": (10, 20), "scale-w3-1": (20, 10+plan.WINDOW+1),
                 "scale-w2-0": (30000, 30005), "scale-w2-1": (30005, 30010)}
        campaigns = {name: dict(machine="north", seconds=2, controls=dict(common=1), pairs=56,
                                results=[], **costs) for name in spans}
        windows = [dict(size=size, start=start, workers=dict(north=dict(busy=100)), completed=count)
                   for size, start, count in [(3, 10, 1), (2, 30000, 2)]]
        report = audit.accounting(db, spans, campaigns, windows, 30011)
        self.assertEqual(report["coordinator_restarts"], 1)
        self.assertEqual(report["overhead"], {"submit": .75})
        self.assertEqual([w["new_inputs"] for w in windows], [1, 0])
        worker = windows[0]["workers"]["north"]
        self.assertEqual(worker["through_cutoff"]["measured_cpu_seconds"], 3)
        self.assertEqual(worker["with_drain"], dict(receipts=2, pairs=112, worker_seconds=4,
                         control_seconds=2, measured_cpu_seconds=6, lane_seconds=68,
                         peak_rss_bytes=345, retained_trial_bytes=912))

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
