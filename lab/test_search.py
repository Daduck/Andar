import sqlite3
import tempfile
from pathlib import Path
from unittest import TestCase
from . import history, search, search_log as log, evidence as e
from . import search_plan as plan


class Selection(TestCase):
    def test_choices_depend_on_observed_score(self):
        for scores, parent in [((2, 1, 0), "w16t4"), ((1, 3, 0), "q8")]:
            past = dict(zip(plan.SPACE, scores))
            name, actual, _ = plan.choose("adaptive", past)
            self.assertEqual(parent, actual)
            self.assertEqual(parent[0], name[0])
            self.assertEqual(plan.choose("fixed", past)[0], "q2")

    def test_exploration_and_exhaustion(self):
        past = {}
        for i in range(len(plan.SPACE)):
            name, parent, why = plan.choose("adaptive", past)
            if i % 3 == 2:
                self.assertEqual(why, "explore")
            self.assertNotIn(name, past)
            if parent:
                self.assertIn(parent, past)
            past[name] = i
        self.assertEqual(set(past), set(plan.SPACE))
        self.assertTrue(all(w != "order-32" for w, _ in plan.CELLS))

    def test_serial_and_parallel_are_distinct(self):
        job = dict(depth=1, seed=42, stage="comparison", workload="repeat",
                   candidate=plan.ENGINE)
        row = dict(A=dict(file_reads=1), B=dict(file_reads=2), cache_bytes=12345, slots=1)
        screens = {"lru": {"repeat/32768": dict(a_misses=1, b_misses=2, cache_bytes=12345, slots=1)}}
        plan.verify_serial(job, dict(candidate=row), screens)
        row["B"]["file_reads"] += 1
        with self.assertRaises(e.Invalid):
            plan.verify_serial(job, dict(candidate=row), screens)
        plan.verify_serial(dict(job, depth=16), dict(candidate=row), screens)

    def test_worst_can_outweigh_mixed(self):
        def rows(n):
            return {f"{w}/{k}": dict(source_bytes=n, policy="lru", slots=1, cache_bytes=8192)
                    for w, k in plan.CELLS}
        sample = rows(80)
        sample["repeat/32768"]["source_bytes"] = 200
        result = plan.evaluate(sample, dict(lru=rows(100), clock=rows(101)))
        self.assertGreater(result["mean"], 0)
        self.assertLess(result["score"], 0)
        self.assertEqual(result["worst"], -100)


class Recovery(TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = history.connect(self.root)
        self.addCleanup(self.db.close)

    def test_loss_pause_retry(self):
        log.create(self.db, log.config("check", trials=1), {})
        j = log.Journal(self.db)
        search.reserve(self.db, j, self.root)
        log.change(self.db, "pause")
        j = log.recover(self.db, log.Journal(self.db))
        self.assertEqual(j.state, "pause")
        self.assertEqual(j.pending["candidate"], "lru")
        self.assertEqual(j.used["seconds"], 15)
        self.assertEqual(j.used["cpu_seconds"], 30)
        self.assertEqual(j.used["trials"], 1)
        log.change(self.db, "resume")
        search.reserve(self.db, j, self.root)
        self.assertEqual(log.control(self.db), "exhausted")
        with self.assertRaises(e.Invalid):
            log.change(self.db, "resume")
        with self.assertRaises(sqlite3.IntegrityError):
            self.db.execute("DELETE FROM search")

    def test_disk(self):
        log.create(self.db, log.config("check", disk_mib=1), {})
        search.reserve(self.db, log.Journal(self.db), self.root)
        j = log.Journal(self.db)
        self.assertEqual(j.reason, "disk")
        self.assertEqual(j.used["trials"], 0)

    def test_utc_midnight_and_interval(self):
        log.create(self.db, log.config("check", hours=[22, 6], interval=90), {})
        j = log.Journal(self.db)
        self.assertEqual(search.window(j, 86400), 86400)
        self.assertEqual(search.window(j, 86400+6*3600-50), 86400+22*3600)
        j.last_round = 86400
        self.assertEqual(search.window(j, 86401), 86490)


    def test_public_projection_and_bad_dispatch(self):
        from . import public
        log.create(self.db, log.config("check"), dict(build=dict(os="linux"), host="/private"))
        raw = public.publish(self.root)
        self.assertNotIn(b"/private", raw)
        self.assertEqual(raw, public.publish(self.root))
        log.add(self.db, "reserved", job=dict(stage="control", candidate="/private"))
        with self.assertRaises(e.Invalid):
            public.publish(self.root)
        self.assertEqual(raw, (self.root / "progress.json").read_bytes())

    def test_holdout_mask_and_noise(self):
        from . import search_report as report
        seed, name = plan.HOLDOUT[1]
        self.assertEqual(report.label(dict(seed=seed, workload=name)), "reserved 2")
        job = dict(stage="comparison", depth=16, workload="mixed", candidate=plan.ENGINE)
        metrics = {k: dict(outcome="improved", median=12, count=9) for k in report.COSTS}
        self.assertEqual(report.decision(job, metrics), "cell passed")
        metrics[report.BYTES]["median"] = 19.999
        self.assertEqual(report.decision(dict(job, candidate="q2"), metrics), "byte target missed")
        metrics[report.TAIL]["outcome"] = "inconclusive"
        self.assertEqual(report.decision(job, metrics), "inconclusive")
        metrics[report.TAIL].update(outcome="unchanged", median=3)
        self.assertEqual(report.decision(job, metrics), "engine target missed")
        metrics[report.TAIL].update(outcome="regressed", median=-7)
        self.assertEqual(report.decision(job, metrics), "A guardrail missed")


    def test_bad_accounting_and_cancel(self):
        log.create(self.db, log.config("check"), {})
        j = log.Journal(self.db)
        search.reserve(self.db, j, self.root)
        log.change(self.db, "cancel")
        log.recover(self.db, j)
        self.assertEqual(log.control(self.db), "cancel")
        with self.assertRaises(e.Invalid):
            j.finish("interrupted", dict(seconds=1, cpu_seconds=0, peak=1, disk=0), 0)

    def test_stagnation_freezes_selection(self):
        flow = plan.screens(log.config("series", patience=1))
        job = next(flow)
        count = 0
        while True:
            result = {f"{w}/{k}": dict(source_bytes=8192, policy=job["candidate"],
                                        slots=1, cache_bytes=8192) for w, k in plan.CELLS}
            count += job["stage"] == "screen"
            try:
                job = flow.send(result)
            except StopIteration as stop:
                self.assertEqual(stop.value, dict.fromkeys(plan.ARMS, plan.SPACE[0]))
                break
        self.assertEqual(count, 4)

    def test_budget_and_noise_extensions(self):
        log.create(self.db, log.config("series", cpu_seconds=4), {})
        j = log.Journal(self.db)
        search.reserve(self.db, j, self.root)
        self.assertEqual(j.active["duration"], 2)

        def pairs(seconds, scale):
            ref = dict(seconds=seconds, A=dict(p99_ns=100, requests_per_second=100))
            other = dict(seconds=seconds, A=dict(p99_ns=scale, requests_per_second=100))
            return [dict(reference=ref, candidate=other)] * 5

        self.assertFalse(plan.unstable(pairs(.2, 100)))
        self.assertTrue(plan.unstable(pairs(.05, 100)))
        self.assertTrue(plan.unstable(pairs(.2, 110)))


    def test_wait_only_on_lease_contention(self):
        from unittest.mock import patch
        from contextlib import nullcontext
        from . import slot
        with patch.object(slot, "_acquire", side_effect=[BlockingIOError(), nullcontext()]):
            with slot.exclusive(float("inf")):
                pass
        with patch.object(slot, "_acquire", side_effect=BlockingIOError()):
            for cutoff in (None, 0):
                with self.assertRaises(BlockingIOError), slot.exclusive(cutoff):
                    self.fail("overlapping workers")
