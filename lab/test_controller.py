"""Exercise Windows logon handoff with synthetic keys and local-only modules."""
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import time
import unittest


@unittest.skipUnless(os.name == "nt", "Windows user encryption and task controller")
class ControllerTests(unittest.TestCase):
    def test_only_successful_uploads_rotate_and_retire_the_pilot(self):
        source = Path(__file__).resolve().parents[1]/"bench/dashboard/controller.ps1"
        with tempfile.TemporaryDirectory(prefix="relay test ") as directory:
            root = Path(directory)
            shutil.copyfile(source, root/"controller.ps1")
            pilot = root/"pilot"
            pilot.mkdir()
            status = root/"status.json"
            config = dict(python=sys.executable, status=str(status), probes="unused",
                          wrangler="unused", pilot=str(pilot))
            (root/"controller.json").write_text(json.dumps(config))
            lab = root/"lab"
            lab.mkdir()
            (lab/"__init__.py").touch()
            (lab/"telemetry.py").touch()
            (lab/"usage.py").write_text(
                'import os\nassert "ANDAR_R2_SECRET" not in os.environ\n')
            (lab/"relay.py").write_text("""
import json, os, sys
from pathlib import Path
assert os.environ["ANDAR_R2_SECRET"] == "synthetic"
assert os.environ["ANDAR_R2_KEY_ID"] == "example"
stamp = json.loads(Path(sys.argv[1]).read_bytes())["checked"]
Path("status.json").write_text("{}")
print("Published sample", stamp + int(Path("mismatch").exists()))
""")
            env = {k:v for k, v in os.environ.items()
                   if not k.upper().startswith(("ANDAR_", "CLOUDFLARE_", "PYTHONPATH", "PSMODULEPATH"))}
            shell = ["powershell.exe", "-NoProfile", "-NonInteractive"]

            def invoke(*args):
                return subprocess.run([*shell, *args], env=env, cwd=root, capture_output=True, timeout=30)

            setup = invoke("-Command", "$ErrorActionPreference='Stop'; "
                           "'example','synthetic' | ForEach-Object { "
                           "ConvertTo-SecureString $_ -AsPlainText -Force | ConvertFrom-SecureString "
                           "} | Set-Content -LiteralPath writer.dpapi -Encoding Ascii")
            self.assertEqual(setup.returncode, 0)
            self.assertTrue((root/"writer.dpapi").exists())
            # A parent shell can put incompatible modules ahead of the Windows
            # host's own cmdlets. Exercise both entry points with that ordering.
            shadow = root/"modules"/"Microsoft.PowerShell.Security"
            shadow.mkdir(parents=True)
            (shadow/"Microsoft.PowerShell.Security.psm1").write_text(
                "throw 'wrong host'\nfunction ConvertTo-SecureString {}\nfunction ConvertFrom-SecureString {}")
            modules = Path(os.environ["SystemRoot"])/"System32/WindowsPowerShell/v1.0/Modules"
            env["PSModulePath"] = os.pathsep.join(map(str, (shadow.parent, modules)))
            configure = source.with_name("configure.ps1").read_text()
            # Run the same import without opening a form or accepting real input.
            preamble, separator, _ = configure.partition("Set-Location -LiteralPath")
            self.assertTrue(separator)
            probe = invoke("-Command", preamble +
                           "'example' | ConvertTo-SecureString -AsPlainText -Force | "
                           "ConvertFrom-SecureString | Out-Null")
            self.assertEqual(probe.returncode, 0)
            start = int(time.time()) - 30

            def attempt(offset, fail=False):
                if fail:
                    (root/"mismatch").touch()
                else:
                    (root/"mismatch").unlink(missing_ok=True)
                status.write_text(json.dumps(dict(checked=start+offset)))
                proc = invoke("-File", "controller.ps1", "-Once")
                state = json.loads((root/"controller-state.json").read_bytes())
                self.assertEqual(proc.returncode != 0, fail, state)
                self.assertEqual(state["state"], "publish-failed" if fail else "published")

            attempt(0, fail=True)
            self.assertFalse((pilot/"stop").exists())
            self.assertFalse((root/"published.json").exists())
            attempt(1)
            self.assertTrue((pilot/"stop").exists())
            attempt(2)
            attempt(3)
            attempt(4, fail=True)
            for name, offset in [("published", 3), ("previous", 2)]:
                row = json.loads((root/(name+".json")).read_bytes())
                self.assertEqual(row, {"checked":start+offset})
