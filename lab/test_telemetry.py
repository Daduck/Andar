import io
import subprocess
import unittest
from unittest.mock import patch

from . import cloud_budget as budget, dashboard, telemetry as t


class TelemetryTests(unittest.TestCase):
    def row(self):
        return t.project("west", dict(cpu_pct=22.3, ram_total_bytes=2**34,
                         ram_free_bytes=2**32, idle_gate_passed=True,
                         hostname="private", activity="idle"), dict(busy=False), 100)

    def test_exact_projection(self):
        row = self.row()
        self.assertNotIn("private", str(row))
        self.assertEqual(row["free"], 4096)
        self.assertTrue(row["gate"])
        dashboard.validate_sample(row)
        for change in (dict(at=True), dict(cpu=float("nan")), dict(free=-1),
                       dict(unknown=0), dict(tools={"ip": 0}), dict(reason="busy"),
                       dict(job={"password": "no"})):
            with self.assertRaises(ValueError):
                dashboard.validate_sample(dict(row, **change))
        for bad in ("-oProxyCommand=test", "a b", "a\n"):
            with self.assertRaises(ValueError):
                t.alias(bad)

    def test_bounded_observation_keeps_evidence_local(self):
        from pathlib import Path
        import tempfile
        from . import operations as ops
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            ops.record(folder, "west", "7c.2b", (10, 90, "interrupted", 10, 24), wait=5, disk=555, reads=12)
            row = ops.read(folder/"west-10.json")
            job = ops.project_job(row, "build")
            self.assertEqual(job, dict(study="7c.2b", state="interrupted", at=90, since=10,
                                       done=10, total=24, wait=5, cause="build"))
            dashboard.validate_sample(dict(self.row(), job=job))
            for bad in [dict(cause="private.exe"), dict(wait=81), dict(since=False),
                        dict(node="west"), dict(state="recorded"), dict(study="private")]:
                with self.assertRaises(ValueError):
                    dashboard.validate_sample(dict(self.row(), job=dict(job, **bad)))
            path = folder/"job.json"
            settings = dict(jobs={"west":str(path)})
            with patch.object(t, "probe", side_effect=lambda *a: dict(self.row(), at=300)):
                t.write(path, dict(job, state="running", cause=None))
                stale = t.collect(settings, {}, 300)["machines"]["west"]["sample"]
                self.assertEqual(stale["reason"], "unknown")
                self.assertIsNone(stale["gate"])
                t.write(path, None)
                clear = t.collect(settings, {}, 300)["machines"]["west"]["sample"]
                self.assertIsNone(clear["job"])
                self.assertTrue(clear["gate"])

    def test_work_and_unknown(self):
        row = self.row()
        row.update(reason="busy", gate=False, job=dict(study="5a", done=2, total=3,
                                                     at=90, state="running"))
        dashboard.validate_sample(row)
        row["job"]["state"] = "finished"
        with self.assertRaises(ValueError):
            dashboard.validate_sample(row)
        row["job"]["done"] = 3
        dashboard.validate_sample(row)

    def test_vm_receipt_is_historical_and_job_failure_keeps_contact(self):
        vm = dict(at=90, version="29.1.1", powered_off=True)
        settings = dict(vm_check=vm, jobs={"west": "missing/report.json"})
        with patch.object(t, "probe", side_effect=lambda *a: self.row()):
            status = t.collect(settings, {}, 101)
        fleet = dashboard.validate_status(status)["machines"]
        self.assertNotIn("vm_check", fleet["north"]["sample"])
        self.assertTrue(fleet["west"]["reachable"])
        west = fleet["west"]["sample"]
        self.assertIsNone(west["gate"])
        self.assertEqual(west["vm_check"], vm)
        for bad in (dict(at=102), dict(version="private"), dict(powered_off=False), dict(key=1)):
            with self.assertRaises(ValueError):
                dashboard.validate_sample(dict(west, vm_check=dict(vm, **bad)))

    def test_local_diagnostics_do_not_expand_the_projection(self):
        message = b"Inspection stopped: SSH inspection timed out after 30 seconds\r\n"
        with patch.object(t.subprocess, "run", return_value=subprocess.CompletedProcess(
                ["private"], 1, stderr=message)):
            with self.assertRaises(t.InspectionTimeout):
                t.command(["private"])
        def sample(name, settings):
            if name == "west":
                raise t.InspectionTimeout("private details")
            return self.row()
        with patch.object(t, "probe", side_effect=sample), patch.object(t.time, "time", return_value=101), \
                patch.object(t.sys, "stderr", new_callable=io.StringIO) as log:
            normal = t.collect({}, {})
            self.assertEqual(log.getvalue(), "")
            report = t.collect({}, {}, diagnostics=True)
            self.assertEqual(log.getvalue(), "101 west inspection-timeout\n")
            self.assertEqual(dashboard.validate_status(report), normal)

    def test_disconnect_and_recovery(self):
        with patch.object(t, "probe", side_effect=lambda *a: self.row()):
            good = t.collect({}, {}, 101)
        with patch.object(t, "probe", side_effect=TimeoutError), \
                patch.object(t, "presence", return_value={"south": False}):
            stale = t.collect({}, good["machines"], 500)
        dashboard.validate_status(stale)
        self.assertFalse(stale["machines"]["south"]["reachable"])
        self.assertIsNone(stale["machines"]["west"]["reachable"])
        self.assertEqual(stale["machines"]["west"]["sample"]["at"], 100)
        with patch.object(t, "probe", side_effect=lambda *a: dict(self.row(), at=510)):
            new = t.collect({}, stale["machines"], 511)
        self.assertTrue(dashboard.validate_status(new)["machines"]["south"]["reachable"])
        with self.assertRaises(ValueError):
            dashboard.validate_status(dict(new, checked=1))

    def test_cost_gate(self):
        other = dict(storage=0, reads=0, writes=0)
        data = dict(checked=1, until=86401, tabs=1, standard=True, static_only=True, other=other)
        self.assertEqual(budget.check(data, 500)["writes"], 44640)
        self.assertEqual(budget.estimate(100)["reads"], 89280)
        for change in (dict(other=dict(other, writes=730000)), dict(checked=600),
                       dict(until=501000), dict(until=500), dict(tabs=50),
                       dict(static_only=False), dict(standard=False), dict(other={})):
            with self.assertRaises(ValueError):
                budget.check(dict(data, **change), 500)
