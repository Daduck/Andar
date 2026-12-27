from concurrent.futures import ThreadPoolExecutor
from contextlib import closing
from copy import deepcopy
from threading import Barrier
import json
from pathlib import Path
import tempfile
import unittest

from . import evidence as e, fleet as f, history as h, overview, pilot, receipt


class Fleet(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.db = f.connect(self.root)
        self.addCleanup(self.db.close)
        self.cfg = json.loads((e.ROOT / "experiments/local.json").read_bytes())
        self.cfg["seeds"] = [42]
        self.identity = dict(build=dict(dirty=False, profile="release", os="linux", commit="test",
                                        lock="lock", binary_sha256="a"*64), evaluator="test", host="test")
        self.scores = [dict(workload=c, candidate=p, metric="source_bytes", value=8192, reference=16384)
                       for c in e.CASES for p in e.CANDIDATES]
        self.spec = dict(config=self.cfg, revision=receipt.revision(self.identity),
                         jobs=[dict(inputs="test", seed=42)], expected=[self.scores])
        allowance = {k: 2 * self.cfg["limits"][k] for k in f.UNITS}
        options = dict(host="127.0.0.1", budget=allowance, ttl=10, revision=self.spec["revision"])
        self.db.execute("INSERT INTO pool VALUES(1,?)", (e.encode(options),))
        f.queue(self.db, self.spec)
        self.auth = {}
        for alias, group in [("one", "host"), ("vm", "host"), ("two", "other")]:
            code = f.invite(self.db, alias, group)
            self.auth[alias] = dict(alias=alias, token=alias * 20)
            caps = dict(**self.cfg["limits"], layers=["simulation"], lanes=2, allowed=[e.digest(self.cfg)])
            reg = dict(code=code, info=dict(identity=self.identity, caps=caps))
            self.send(alias, "enroll", **reg)
            with self.assertRaises(e.Invalid):
                self.send(alias, "enroll", **reg)

    def send(self, alias, op="claim", at=0, **extra):
        msg = dict(**self.auth[alias], op=op, window=900, free=1024)
        with h.transaction(self.db):
            return f.exchange(self.db, msg | extra, at)["status"]

    def test_enrollment_is_distinct_from_invitation_and_first_poll(self):
        f.invite(self.db, "new", "third")
        workers = overview.project(self.db, 1, {})["workers"]
        self.assertEqual(workers[-1]["activity"], "invited")
        self.assertEqual(workers[0]["activity"], "enrolled")
        self.assertIsNone(workers[0]["seen"])
        self.assertEqual(self.send("one", at=1), "active")
        first = overview.project(self.db, 1, {})["workers"][0]
        self.assertEqual(first["activity"], "active")
        self.assertIsNotNone(first["seen"])

    def test_group_budget_follows_the_machine_across_aliases(self):
        opts = f.settings(self.db)
        opts["group_budget"] = {k: self.cfg["limits"][k] for k in f.UNITS}
        self.db.execute("UPDATE pool SET settings=?", (e.encode(opts),))
        self.db.execute("CREATE TABLE contacts(at REAL, alias TEXT, state TEXT)")
        self.assertEqual(self.send("one"), "active")
        self.assertEqual(self.send("vm", at=1), "fenced")
        # A dead lease consumed the whole group's cap. The retry remains
        # eligible on the other group, never on a new alias of this host.
        self.assertEqual(self.send("vm", at=100000), "budget")
        self.assertEqual(self.send("two", at=100001), "active")
        self.assertEqual(self.db.execute("SELECT count(*) FROM contacts").fetchone()[0], 4)

    def test_worker_initiated_request(self):
        code = "x" * 43
        f.approve(self.db, "new", "another", e.digest(code))
        with self.assertRaises(e.Invalid):
            f.approve(self.db, "copy", "another", e.digest(code))
        self.auth["new"] = dict(alias="new", token="t"*43)
        info = dict(identity=self.identity, caps={})
        for wrong in (code + "x", e.digest(code)):
            with self.assertRaises(e.Invalid):
                self.send("new", "enroll", code=wrong, info=info)
        self.assertEqual(self.send("new", "enroll", code=code, info=info), "enrolled")
        with self.assertRaises(e.Invalid):
            self.send("new", "enroll", code=code, info=info)

    def pack(self):
        plan = dict(config=self.cfg, identity=self.identity, jobs=self.spec["jobs"])
        req = dict(version=1, campaign="first", series=e.digest(plan), profile="small", layer="simulation",
                   reference="lru", candidates=list(e.CANDIDATES), job=0, attempt=1, seed=42, inputs="test")
        data = dict(reason=None, seconds=1, cpu=2, peak=100, scores=deepcopy(self.scores), binding=e.digest(req))
        return dict(series=e.digest(plan), state="finished", size=99,
                    rows=[dict(job=0, attempt=1, state="accepted", data=data)])

    def test_raced_final_reservation(self):
        opts = f.settings(self.db)
        opts["budget"]["trials"] = self.cfg["limits"]["trials"]
        self.db.execute("UPDATE pool SET settings=?", (e.encode(opts),))
        other = self.cfg | dict(campaign="second")
        f.queue(self.db, self.spec | dict(config=other))
        for alias in ("one", "two"):
            info = json.loads(self.db.execute("SELECT info FROM workers WHERE alias=?", (alias,)).fetchone()[0])
            info["caps"]["allowed"].append(e.digest(other))
            self.db.execute("UPDATE workers SET info=? WHERE alias=?", (e.encode(info), alias))
        ready = Barrier(2)

        def claim(alias):
            with closing(h.connect(self.root)) as db:
                ready.wait(timeout=5)
                with h.transaction(db):
                    return f.exchange(db, self.auth[alias] | dict(op="claim", free=1024, window=900))["status"]

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(claim, ("one", "two"))), ["active", "budget"])
        with closing(f.connect(self.root)) as db:
            self.assertEqual(f.remaining(db)["trials"], 0)

    def test_loss_fencing_and_delivery(self):
        self.assertEqual(self.send("one"), "active")
        self.assertEqual(self.send("one", "beat", 9, name="first", gen=1, progress=0), "active")
        self.assertEqual(self.send("two", at=11), "idle")
        self.assertEqual(self.send("vm", at=20), "fenced")
        self.assertEqual(self.send("two", at=20), "active")
        self.assertEqual(f.remaining(self.db)["trials"], 0)
        proof = self.pack()
        self.assertEqual(self.send("one", "submit", 21, gen=1, name="first", proof=proof), "late")
        for expected in ("accepted", "duplicate", "conflict"):
            self.assertEqual(self.send("two", "submit", 22, gen=2, name="first", proof=proof), expected)
            if expected == "duplicate":
                proof["size"] += 1
        self.assertEqual(h.History(self.db, "first").trials, 1)
        self.assertEqual(f.remaining(self.db)["trials"], 11)
        assignments = {}
        view = overview.project(self.db, 1, assignments)
        self.assertTrue(view["loopback"])
        self.assertEqual(assignments["first"], view["workers"][2]["machine"])
        self.assertEqual([x["group"] for x in view["workers"]], [1, 1, 2])
        self.assertNotIn("host", e.encode(view))
        self.assertNotIn(self.auth["one"]["token"], e.encode(view))
        self.assertEqual(view["log"][-1]["state"], "conflict")

    def test_pilot_requires_late_result_after_acceptance(self):
        with self.assertRaisesRegex(e.Invalid, "loopback"):
            pilot.audit(self.db)
        self.send("one")
        self.send("two", at=11)
        proof = self.pack()
        self.send("one", "submit", 12, gen=1, name="first", proof=proof)
        self.send("two", "submit", 13, gen=2, name="first", proof=proof)
        accepted = self.db.execute("SELECT * FROM leases WHERE state='accepted'").fetchone()
        for raw in (None, {"state": "lost"}):
            if raw:
                self.send("one", "submit", 14, gen=1, name="first", proof=raw)
            with self.assertRaisesRegex(e.Invalid, "missing late result"):
                pilot.check_failover(self.db, "first", accepted, "one")
        self.send("one", "submit", 15, gen=1, name="first", proof=proof)
        pilot.check_failover(self.db, "first", accepted, "one")
        with self.assertRaises(e.Invalid):
            pilot.check_failover(self.db, "first", accepted, "vm")

    def test_no_partial_import(self):
        self.send("one")
        proof = self.pack()
        proof["rows"][0]["data"]["scores"][-1]["value"] = 0
        self.assertEqual(self.send("one", "submit", name="first", gen=1, proof=proof), "invalid")
        self.assertEqual(h.events(self.db, "first"), [])
        self.send("two")
        self.assertEqual(self.send("two", "submit", name="first", gen=2, proof={}), "invalid")
        self.assertEqual(f.remaining(self.db)["seconds"], 0)

    def test_corrupt_bindings_and_resources(self):
        for key, value in (("binding", "unknown"), ("seconds", 999), ("cpu", 0), ("peak", 2**40)):
            proof = self.pack()
            proof["rows"][0]["data"][key] = value
            with self.assertRaises(e.Invalid), h.transaction(self.db):
                receipt.evaluate(self.db, self.spec, self.identity, proof)
        self.assertEqual(h.events(self.db, "first"), [])

    def test_platform_and_aggregate_limits(self):
        spec = self.spec | dict(platform=dict(os="windows"))
        self.db.execute("UPDATE tasks SET spec=?", (e.encode(spec),))
        self.assertEqual(self.send("one"), "incompatible")
        self.db.execute("UPDATE tasks SET spec=?", (e.encode(self.spec),))
        options = f.settings(self.db)
        options["budget"]["cpu_seconds"] = 599
        self.db.execute("UPDATE pool SET settings=?", (e.encode(options),))
        self.assertEqual(self.send("two"), "budget")
        self.assertEqual(f.remaining(self.db)["cpu_seconds"], 599)

    def test_caps_controls_and_revocation(self):
        f.control(self.db, "pause", "first")
        self.assertEqual(self.send("one"), "idle")
        f.control(self.db, "resume", "first")
        self.assertEqual(self.send("one", free=0), "local-limit")
        self.assertEqual(self.send("one", window=10), "local-limit")
        self.assertEqual(self.send("one"), "active")
        f.control(self.db, "revoke", "one")
        view = overview.project(self.db, 1, {})
        self.assertEqual(view["workers"][0]["activity"], "revoked")
        self.assertEqual(view["log"][-1]["state"], "revoke")
        with self.assertRaises(e.Invalid):
            self.send("one")
        self.assertEqual(self.send("two"), "active")
        f.control(self.db, "cancel", "first")
        self.assertEqual(self.send("two", "beat", gen=2, name="first"), "stop")
        self.assertEqual(self.send("two", "submit", gen=2, name="first", proof={}), "late")
