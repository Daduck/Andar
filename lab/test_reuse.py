from unittest import TestCase
from collections import Counter
import tempfile
from pathlib import Path
from . import evidence as e, history, public, reuse_plan as reuse, reuse_report as report
from . import reuse_check, search, search_log as log, search_report


class Policies(TestCase):
    def test_space_and_choices(self):
        for arm in reuse.ARMS:
            past = {}
            for i in range(48):
                name, parent, why = reuse.proposal(arm, 71, past)
                self.assertNotIn(name, past)
                if parent:
                    self.assertIn(parent, past)
                    self.assertEqual(name.split("-")[0], parent.split("-")[0])
                if arm == "adaptive" and i % 3 == 2:
                    self.assertEqual(why, "explore")
                past[name] = (i, 1, 0)
            self.assertEqual(len(past), 48)
        self.assertNotEqual(reuse.proposal("random", 71, {}), reuse.proposal("random", 137, {}))
        self.assertEqual(len(set(reuse.FULL)), 87)
        self.assertFalse(set(reuse.EXTEND) & set(reuse.QUICK))
        self.assertLess(reuse.priority([-5, 0]), reuse.priority([-5.001, 50]))
        self.assertLess(reuse.priority([-4, 0]), reuse.priority([-5, 50]))
        with self.assertRaises(e.Invalid):
            log.config("hour", rounds=7)

    def test_reconstruct_schedule(self):
        def step(job):
            stage = job["stage"]
            if stage in reuse.CELLS:
                self.assertNotIn(job["seed"], {s for s, w in reuse.HOLDOUT})
                return {k: dict(reference_slots=2, slots=2, range_pages=None, source_bytes=100,
                                policy=job["candidate"]) for k in reuse.CELLS[stage]}
            if stage == "snapshot":
                return dict(seed=job["seed"])
            if stage == "preflight":
                return {}
            row = dict(seconds=1, A=dict(p99_ns=100, requests_per_second=100),
                       all=dict(file_bytes=100))
            return dict(reference=row, candidate=row)

        flow = reuse.schedule(log.config("overnight", rounds=8, patience=2))
        jobs = []
        job = next(flow)
        while True:
            jobs.append(job)
            try:
                job = flow.send(step(job))
            except StopIteration:
                break
        counts = Counter(j["stage"] for j in jobs)
        self.assertEqual(counts["quick"], 4*3*3)
        self.assertEqual(counts["extend"], 2*3*3)
        self.assertEqual(counts["full"], 7*3)
        self.assertEqual(counts["precision"], 45)
        first = next(j for j in jobs if j["stage"] == "snapshot")
        self.assertEqual(set(first["selected"]), set(reuse.ARMS))
        files = [j for j in jobs if j["stage"] == "comparison"]
        self.assertTrue(all(j["planned"] == 5 and j["epochs"] == 4 for j in files))
        self.assertEqual(set(j["workload"] for j in files if j["seed"] == 42), set(reuse.WORKLOADS))
        reserved = [j for j in files if j["seed"] != 42]
        self.assertEqual(reserved, files[-30:])
        self.assertEqual(len(set(j["candidate"] for j in reserved)), 1)
        self.assertEqual({search_report.label(j) for j in reserved},
                         {"reserved 1", "reserved 2", "reserved 3"})

    def test_missing_and_noisy_cells_never_qualify(self):
        candidate = reuse.SPACE[0]
        rows = [dict(stage="comparison", depth=d, workload=w, candidate=candidate,
                     decision="cell passed", metrics={m: dict(outcome="improved")
                     for m in search_report.COSTS})
                for d in (1, 16) for w in (*reuse.WORKLOADS, "reserved 1", "reserved 2", "reserved 3")]
        self.assertEqual(next(report.verdicts(rows, True))["decision"], "eligible for review")
        self.assertEqual(next(report.verdicts(rows[:-1], True))["decision"], "partial panel")
        self.assertEqual(next(report.verdicts(rows, False))["decision"], "pending")
        rows[-1]["decision"] = "inconclusive"
        self.assertEqual(next(report.verdicts(rows, True))["decision"], "inconclusive")
        rows[-1]["decision"] = "A guardrail missed"
        self.assertEqual(next(report.verdicts(rows, True))["decision"], "rejected")

    def test_mismatched_budget_or_serial_prediction(self):
        key = "at/32768"
        row = dict.fromkeys(reuse_check.COUNTERS, 0)
        row.update(policy="direct", reference_slots=10, range_pages=10, a_bypass=100000,
                   b_bypass=32768, a_misses=100000, b_misses=32768, source_bytes=132768*8192)
        job = dict(stage="preflight", workload="at", names=["direct", "lru"])
        cached = dict(row, policy="lru", slots=10, cache_bytes=81920)
        proof = dict(allocation=dict(lru=[81920, 10], direct=[0, 0]),
                     serial=dict(lru=cached, direct=row))
        reuse_check.check(job, proof)
        cached["slots"] = 9
        with self.assertRaises(e.Invalid):
            reuse_check.validate("lru", {key: cached}, [key])
        job.update(stage="comparison", depth=1, serial=proof["serial"], epochs=4, candidate="direct")
        with self.assertRaises(e.Invalid):
            reuse_check.check(job, dict(candidate=dict(A=dict(file_reads=100000))))

    def test_compatibility_is_private_and_scoped_to_one_export(self):
        with tempfile.TemporaryDirectory() as tmp:
            roots = []
            for i, host in enumerate(("private-a", "private-b", "private-a")):
                root = Path(tmp) / str(i)
                roots.append(root)
                db = history.connect(root)
                try:
                    log.create(db, log.config("hour"), dict(build=dict(os="linux"), host=host))
                finally:
                    db.close()
            view = public.snapshot(roots)
            self.assertEqual([s["cohort"] for s in view["searches"]], [1, 2, 1])
            self.assertNotIn("private-", e.encode(view))

    def test_recover_and_mask(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            db = history.connect(root)
            try:
                log.create(db, log.config("explore"), dict(build=dict(os="windows")))
                search.reserve(db, log.Journal(db), root)
                j = log.recover(db, log.Journal(db))
                self.assertEqual(j.used["seconds"], 15)
                self.assertEqual(j.pending["stage"], "full")
                raw = public.publish(root)
                self.assertNotIn(b"search_seed", raw)
                self.assertEqual(raw, public.publish(root))
            finally:
                db.close()
