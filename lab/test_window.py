import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

from . import window


def fixture(duration=6000, idle_pct=90, **changes):
    rows = [f"window-v1 {duration} 10"]
    for ms in range(0, duration+1, 200):
        row = dict(idle=600, ms=ms, free=900+idle_pct*ms//10, total=1000+10*ms, ram=12000,
                   disk=-1, starts=1, exits=2, cpu=100*ms, cost=2000, kinds="-")
        if ms == duration:
            row.update(changes)
        rows.append(" ".join(map(str, row.values())))
    return ("\r\n".join(rows)+"\r\n").encode()


class WindowTests(unittest.TestCase):
    def test_duration_and_cost(self):
        report = window.audit(fixture(600000), 10)
        self.assertTrue(report["passed"])
        self.assertEqual(report["samples"], 3001)
        self.assertEqual(report["disk_unknown"], 3001)
        self.assertEqual(report["peak_cpu_pct"], 10)
        self.assertEqual(report["observer_cpu_us"], 60000000)

    def test_refusals(self):
        for fields, reason in [(dict(idle=599), "activity"), (dict(ram=11775), "memory"),
                               (dict(ms=6301), "gap"), (dict(cpu=1500001), "observer"),
                               (dict(kinds="andar,build"), "build")]:
            result = window.audit(fixture(**fields), 10, True)
            self.assertFalse(result["passed"])
            self.assertIn(reason, result["refused"])
        self.assertEqual(window.audit(fixture(idle_pct=75), 10, True)["refused"], ["cpu"])

    def test_identity_privacy_and_sticky_refusal(self):
        raw = fixture()
        with self.assertRaises(ValueError):
            window.audit(raw, 10)
        for data in (raw[:-1], raw[:-80]+b"\n", raw.replace(b" 10\r", b" 1\r"),
                     fixture(kinds="private.exe"), fixture(ms=4), fixture(total=0),
                     raw.replace(b"600 200 ", b"500 200 "), raw+raw):
            with self.assertRaises(ValueError):
                window.audit(data, 10, True)

class MemberTests(unittest.TestCase):
    def test_receipt_binding_and_observed_competition(self):
        from . import activity
        host, observations = [], []
        for i, ticket in enumerate(activity.tickets("1"*32, "sync", 8, cost=True)):
            receipt = f"{ticket} clear 1 5 5 10"
            host.append(receipt)
            observations.append(receipt)
            for n in (i, i+1):
                observations.append(f"610 {n*5} {9*n} {100+10*n} 7000 -1 0 0 {10*n} 12 - {100*n} {50*n}")

        def audit(rows, points):
            return window.observed(("\n".join(rows)+"\n").encode(), ("\n".join(points)+"\n").encode(), 10)

        self.assertEqual(audit(host, observations)["refused"], [])
        for bad in (observations[:-1], observations+[observations[-1]], observations[3:],
                    [s.replace(" 7000 ", " 1000 ") for s in observations]):
            with self.assertRaises(ValueError):
                audit(host, bad)
        self.assertEqual(audit(host, observations)["vm_logical_bytes"], {"read":7200, "written":3600})
        with self.assertRaises(ValueError):
            audit(host, observations[:-1]+[observations[-1].replace("7200 3600", "0 0")])
        observations[-1] = observations[-1].replace(" - ", " build,python ")
        with self.assertRaises(ValueError):
            audit(host, observations)
        observations[-3] = host[-1] = host[-1].replace("clear", "busy")
        self.assertEqual(audit(host, observations)["refused"], ["build", "python"])

    @unittest.skipUnless(os.name == "nt", "Windows host process")
    def test_remote_cpu_stop(self):
        # A fake clock delivers a 50% interval. Exercise the real transport
        # without requiring a VM, a quiet desktop or any privileged counters.
        with tempfile.TemporaryDirectory() as work:
            folder = Path(work)
            script = Path(__file__).resolve().parents[1]/"bench/observer/watch.ps1"
            (folder/"watch.ps1").write_bytes(script.read_bytes())
            (folder/"HostLoad.cs").write_text("""
public class HostLoad {
    int i;
    public class Point {
        public long Idle, Total;
        public int MiB = 5000, VmRead = -1, VmWritten = -1;
        public string Categories = "-";
        public override string ToString() {
            return Total + " " + Idle + " " + Total + " 5000 -1 0 0 0 10 -";
        }
    }
    public Point Read(int child, int vm) {
        i++;
        return new Point { Idle=i, Total=2*i };
    }
}
""")
            (folder/"idle.ps1").write_text("function Get-DesktopActivity {return 700}")
            (folder/"fake.py").write_text("""
for phase in ('open', 'begin', 'end'):
    print('1'*32+':sync-8-stream-0-0:'+phase, flush=True)
    input()
""")
            result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                                     "-File", "watch.ps1", "-ActivityScript", str(folder/"idle.ps1"),
                                     "-IdleMinutes", "10", "-Journal", str(folder/"host.log"),
                                     "-FilePath", sys.executable, "-ArgumentLine", "fake.py",
                                     "-Cost", "-Frequency", "-Unit", "sync-8", "-ObservedVm", "42"],
                                    cwd=work, capture_output=True, timeout=15)
            self.assertNotEqual(result.returncode, 0)
            self.assertTrue((folder/"host.log.load").exists(), result.stderr)
            report = window.observed((folder/"host.log").read_bytes(),
                                     (folder/"host.log.load").read_bytes(), 10)
            self.assertEqual(report["refused"], ["cpu"])
