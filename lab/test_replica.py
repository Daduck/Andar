from collections import Counter
from types import SimpleNamespace
import unittest

from . import evidence as e, history, paired, receipt, replica


class Panel(unittest.TestCase):
    def test_frozen_definitions(self):
        for confirm, names in [(False, replica.PRIMARY), (True, replica.CONFIRM)]:
            for name in names:
                cfg = replica.definition("example", name, confirm)
                history.validate(cfg)
                jobs = list(paired.jobs(cfg, "test"))
                self.assertLess(len(jobs), cfg["limits"]["trials"])
                self.assertLessEqual(len(jobs), 200)
                precision = [j for j in jobs if j["stage"] == "precision"]
                if name == "mixed" and not confirm:
                    self.assertEqual(Counter(j["epochs"] for j in precision), {1:15, 4:15, 16:15})
                else:
                    self.assertFalse(precision)
                with self.assertRaises(e.Invalid):
                    history.validate(dict(cfg, seeds=[42]))

    def test_panel_binding(self):
        for name in ("mixed", "repeat", "range-2112"):
            jobs = list(paired.jobs(replica.definition("test", name), "inputs"))
            h = SimpleNamespace(jobs=jobs, latest={})
            for i, job in enumerate(jobs):
                req = paired.bind(h, dict(job, job=i))
                # Same duration as common, independent calibration and A/A.
                panel = job["panel"]
                self.assertEqual(req["epochs"], job.get("epochs", 4))
                if job["stage"] == "comparison":
                    self.assertEqual(req["reference"], {"q2":"q2", "opposite":"lru",
                                                        "local":"lru"}.get(panel, "clock"))
                n = 100 if req["epochs"] == 4 else 120
                pair = {role: dict(A=dict(p99_ns=v, requests_per_second=v))
                        for role, v in (("reference", 100), ("candidate", n))}
                score = dict(reference=10, value=11 if panel == "local" else 9)
                h.latest[i] = dict(state="accepted", payload=dict(source={}, members=pair, scores=[score]))

    def test_supplement_is_distinct_and_frozen(self):
        for i in (0, 1):
            cfg = replica.supplement(i)
            history.validate(cfg)
            self.assertNotIn(cfg["seeds"][0], replica.CONFIRM.values())
            self.assertEqual(len(list(paired.jobs(cfg, "inputs"))), 26)
            self.assertEqual(replica.panel_name(cfg["seeds"][0]), "supplement")
            with self.assertRaises(e.Invalid):
                history.validate(dict(cfg, workload="repeat"))

    def test_signed_agreement(self):
        same = ["improved"]*2
        self.assertEqual(replica.agreement(same, [20, 19.99], True), "below target")
        self.assertEqual(replica.agreement(same, [20, 20], True), "improved")
        self.assertEqual(replica.agreement(same, [1, 2], False), "improved")
        self.assertEqual(replica.agreement(["regressed", "improved"], [-9, 8], False), "divergent")
        self.assertEqual(replica.agreement(["inconclusive", "improved"], [8, 8], True), "inconclusive")
        self.assertEqual(replica.agreement(["improved"], [12], True), "pending")

    def test_lost_confirmation_is_not_pending_or_a_regression(self):
        item = dict(state="accepted", stage="comparison", candidate=replica.POLICY,
                    panel="common", depth=16, seed="confirmation", reference="lru",
                    scores=[dict(metric=k, count=5, median=12, outcome="improved")
                            for k in replica.METRICS])
        view = dict(generator=3, state="finished", attempts=[item], machine="Host 1",
                    workload="mixed")
        cfg = replica.definition("example", "mixed", True)

        def verdict(state, config):
            row, = replica.review([view], [(state, config)])
            self.assertEqual(len(row["cells"]), 1)
            return set(row["status"].values())

        for state in ("expired", "invalid", "failed", "cancelled", "revoked"):
            self.assertEqual(verdict(state, cfg), {"incomplete"})
        for state in ("queued", "paused", "active", "held"):
            self.assertEqual(verdict(state, cfg), {"pending"})
        for other in (replica.supplement(1), replica.definition("example", "repeat", True),
                      replica.definition("example", "mixed"), {"version": 1}):
            self.assertEqual(verdict("expired", other), {"pending"})

    def test_fixed_cost_offset(self):
        predictions = {p: dict(cache_bytes=size, slots=slots) for p, size, slots in [
            ("direct", 0, 0), (replica.POLICY, 33548911, 4047),
            ("lru", 33549303, 4055), ("clock", 33549303, 4055), ("q2", 33549303, 4055)]}
        source = dict(sha256="b"*64, attempt=1, allocation={
            p: [row["cache_bytes"] + (16 if row["slots"] else 0), row["slots"]]
            for p, row in predictions.items()})
        receipt.allocation(source, {"version":3}, predictions)
        source["allocation"][replica.POLICY][0] -= 16
        with self.assertRaises(e.Invalid):
            receipt.allocation(source, {"version":3}, predictions)
