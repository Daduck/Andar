import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch

from . import activity, evidence, observer


NONCE = "a"*32
KEYS = list(activity.tickets(NONCE, "sync", 8))


class ActivityTests(unittest.TestCase):
    def test_exact_boundaries_and_order(self):
        lines = [k+" clear 2 500 1000 100" for k in KEYS]

        def audit(rows):
            return activity.audit(("\n".join(rows)+"\n").encode(), NONCE, "sync", 8)

        self.assertEqual(audit(lines), dict(members=12, samples=72, max_gap_ms=500, peak_cpu_pct=100))
        for bad in (lines[1:], lines[::-1], lines+[lines[-1]], [lines[1]]+lines[1:]):
            with self.assertRaises(evidence.Invalid):
                audit(bad)
        for old, new in (("clear", "unknown"), ("clear", "busy"), ("clear", "active"),
                         ("500", "501"), ("1000", "1001"), (" 2 ", " 0 "), (NONCE, "b"*32)):
            with self.assertRaises(evidence.Invalid):
                audit([lines[0].replace(old, new)]+lines[1:])
        with self.assertRaises(evidence.Invalid):
            observer.launch(Path("."), "sync", 8, True, b"", binary=True,
                            stock_only=True, exposure="guarded-stock")

    def test_container_pipe_stops_on_wrong_request_or_lost_reply(self):
        code = """
import sys
assert sys.stdin.buffer.read(3)==b'abc'
print('ADMIT '+sys.argv[1], file=sys.stderr, flush=True)
if sys.stdin.readline().strip()!=sys.argv[1]+' clear 1 7 7 0':
    sys.exit(2)
print('archive')
"""
        with tempfile.TemporaryFile() as err, tempfile.TemporaryFile() as out:
            cmd = [sys.executable, "-c", code, KEYS[0]]
            with patch.object(activity, "reply", return_value=KEYS[0]+" clear 1 7 7 0") as reply:
                activity.exchange(cmd, b"abc", out, err, 5, KEYS[:1])
                with self.assertRaisesRegex(evidence.Invalid, "unexpected host"):
                    activity.exchange(cmd, b"abc", out, err, 5, KEYS[1:])
                reply.assert_called_once()
            with patch.object(activity, "reply", side_effect=TimeoutError):
                with self.assertRaises(TimeoutError):
                    activity.exchange(cmd, b"abc", out, err, 5, KEYS[:1])
            out.seek(0)
            self.assertEqual(out.read().strip(), b"archive")

    def test_host_transcript_must_match_the_cells(self):
        cells, rows = {}, []
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            host = root/"host.log"
            for m, w in observer.CELLS:
                text = "".join(k+" clear 1 1 1 0\n" for k in activity.tickets(NONCE, m, w))
                cells[root/f"{m}-{w}"] = {"activity": text.encode()}
                rows.append(text)
            request = dict(stage="guarded-stock", nonce=NONCE)
            with patch("lab.pressure.read", return_value=request), \
                    patch.object(observer, "files", side_effect=cells.get):
                host.write_text("".join(rows))
                self.assertEqual(activity.diagnose(host)["state"], "awaiting verification")
                self.assertEqual(activity.confirm(root, host), 144)
                host.write_bytes("".join(rows).rstrip().encode())
                with self.assertRaises(evidence.Invalid):
                    activity.confirm(root, host)
                host.write_text("".join(rows).replace("1 1 1 0", "1 1 1 2", 1))
                with self.assertRaises(evidence.Invalid):
                    activity.confirm(root, host)

    def test_cost_refusal_after_the_third_pair(self):
        with tempfile.TemporaryDirectory() as folder:
            host = Path(folder)/"host.log"
            keys = list(activity.tickets(NONCE, "sync", 8, cost=True))
            prefix = "".join(k+" clear 1 150 150 3\n" for k in keys[:18])
            host.write_text(prefix+keys[18]+" busy 1 152 152 96\n")
            result = activity.diagnose(host, cost=True)
            self.assertEqual((result["completed"], result["state"], result["last"]),
                             (6, "busy", "sync-8-stream-3-0:open"))
            with self.assertRaises(evidence.Invalid):
                activity.diagnose(host)
            host.write_text(host.read_text()+keys[19]+" clear 1 150 150 3\n")
            with self.assertRaises(evidence.Invalid):
                activity.diagnose(host, cost=True)

    def test_partial_log_cannot_clear_a_refusal(self):
        with tempfile.TemporaryDirectory() as folder:
            host = Path(folder)/"host.log"
            prefix = "".join(k+" clear 2 170 320 8\n" for k in KEYS[:5])
            host.write_text(prefix)
            self.assertEqual(activity.diagnose(host)["state"], "incomplete")
            denied = prefix+KEYS[5]+" busy 4 200 650 12\n"
            host.write_text(denied)
            self.assertEqual(activity.diagnose(host), dict(state="busy", completed=1,
                             last="sync-8-stream-0-1:end", samples=14, max_gap_ms=200))
            host.write_text(denied+KEYS[6]+" clear 1 1 1 0\n")
            with self.assertRaises(evidence.Invalid):
                activity.diagnose(host)

    @unittest.skipUnless(os.name == "nt", "Windows host process")
    def test_controller_rejects_reuse_and_busy_helpers(self):
        project = Path(__file__).resolve().parents[1]
        script = """
$ErrorActionPreference = 'Stop'
. ./bench/observer/controller.ps1
$script:helperLog = [IO.StringWriter]::new()
$script:helpers = @{17=@{role='example';born=1;first=0;previous=0}}
$p = [pscustomobject]@{Id=17;ProcessName='python';StartTime=1;CPU=0.01}
if (!(Test-ControllerHelper $p 0)) {throw 'quiet'}
$p.CPU=0.08
if (Test-ControllerHelper $p 0) {throw 'burst'}
$p.StartTime=2
if (Test-ControllerHelper $p 0) {throw 'reuse'}
$p.StartTime=1
$p.CPU=0.05
if (Test-ControllerHelper $p 0) {throw 'regression'}
$p.Id=18
if (Test-ControllerHelper $p 0) {throw 'new process'}
"""
        subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive", "-Command", script],
                       cwd=project, check=True, timeout=30)

    @unittest.skipUnless(os.name == "nt", "Windows host process")
    def test_windows_probe_round_trip(self):
        project = Path(__file__).resolve().parents[1]
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            script = root/"sample.ps1"
            script.write_text("function Get-DesktopActivity {return 800}\nfunction Get-Process {}\n")
            for cost, unit in [(False, None), (True, None), (True, "worker-128")]:
                host = root/(unit or ("cost.log" if cost else "probe.log"))
                args = (["--cost"] if cost else [])+(["--unit", unit] if unit else [])
                result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                                         "-File", str(project/"bench/observer/watch.ps1"),
                                         "-ActivityScript", str(script), "-IdleMinutes", "10",
                                         "-Journal", str(host), "-FilePath", sys.executable,
                                         "-Probe", *(["-Cost"] if cost else []),
                                         *(["-Unit", unit] if unit else []),
                                         "-ArgumentLine", " ".join(["-m lab.activity --probe", *args])],
                                        cwd=project, capture_output=True, timeout=30)
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(activity.diagnose(host, cost=cost, unit=unit)["state"], "probe")
                self.assertEqual(len(host.read_text().splitlines()), 72 if unit else 288 if cost else 144)

    @unittest.skipUnless(os.name == "nt", "Windows host process")
    def test_windows_sticky_refusal(self):
        # A disposable producer, no Docker or real jobs. The process samples
        # are synthetic so that this test can run under any CI runner.
        watch = Path(__file__).resolve().parents[1]/"bench/observer/watch.ps1"
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root/"fake.py").write_text(f"""
import time
for key in {KEYS[:3]!r}:
    print(key, flush=True)
    if "clear" not in input():
        break
    if key.endswith("begin"):
        time.sleep(0.65)
""")
            for state in ("unknown", "busy", "active", "gap"):
                script = root/"sample.ps1"
                script.write_text("""
$script:tick = 0
function Get-DesktopActivity {
    $script:tick++
    if ($script:tick -eq 5) {
        if ('CASE' -eq 'unknown') {return $null}
        if ('CASE' -eq 'active') {return 1}
        if ('CASE' -eq 'gap') {Start-Sleep -Milliseconds 550}
    }
    return 650
}
function Get-Process {
    if ($script:tick -eq 5 -and 'CASE' -eq 'busy') {
        [pscustomobject]@{Id=0;ProcessName='Runner.Worker'}
    }
}
""".replace("CASE", state))
                log = root/(state+".log")
                result = subprocess.run(["powershell.exe", "-NoProfile", "-NonInteractive",
                                         "-File", str(watch), "-ActivityScript", str(script),
                                         "-IdleMinutes", "10", "-Journal", str(log),
                                         "-FilePath", sys.executable, "-ArgumentLine", "fake.py"],
                                        cwd=root, capture_output=True, timeout=15)
                self.assertNotEqual(result.returncode, 0)
                self.assertIn(KEYS[2]+" "+state+" ", log.read_text(), result.stderr)
