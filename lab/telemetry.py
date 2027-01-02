"""Controller-only, read-only fleet samples. No remote commands from web input."""
import argparse
import base64
import concurrent.futures
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import tempfile
import time

from . import dashboard

NAMES = ("north", "west", "south")
SSH = ["ssh", "-T", "-o", "BatchMode=yes", "-o", "StrictHostKeyChecking=yes",
       "-o", "ForwardAgent=no", "-o", "ClearAllForwardings=yes", "-o", "ConnectTimeout=6"]
TOOLS = ("python", "rust", "docker")
WIN = r"""
$ProgressPreference='SilentlyContinue'
$docker=Get-Command docker.exe -ErrorAction SilentlyContinue
$engine='missing'
if($docker){
    $v=& docker.exe version --format '{{.Server.Version}}' 2>&1 | Out-String
    $engine=if($LASTEXITCODE -eq 0){'available'}elseif($v -match 'permission denied|access is denied'){'denied'}else{'unavailable'}
}
[ordered]@{
 python=if(Get-Command python.exe -ErrorAction SilentlyContinue){'available'}else{'missing'}
 rust=if((Get-Command rustc.exe -ErrorAction SilentlyContinue) -or (Test-Path "$HOME\.cargo\bin\rustc.exe")){'available'}else{'missing'}
 docker=$engine
 busy=[bool](Get-Process 'andar-bench','Runner.Worker','cargo','rustc','qemu-system-x86_64' -ErrorAction SilentlyContinue)
} | ConvertTo-Json -Compress
"""
LOCAL = r"""
$os=Get-CimInstance Win32_OperatingSystem
$cpu=Get-CimInstance Win32_Processor | Measure-Object LoadPercentage -Average
@{ram_free_bytes=1024L*$os.FreePhysicalMemory;ram_total_bytes=1024L*$os.TotalVisibleMemorySize;cpu_pct=$cpu.Average}|ConvertTo-Json -Compress
"""
MAC = """p=missing; r=missing; d=missing
command -v python3 >/dev/null && p=available
test -x "$HOME/.cargo/bin/rustc" && r=available
if command -v docker >/dev/null; then d=unavailable; docker version --format '{{.Server.Version}}' >/dev/null 2>&1 && d=available; fi
printf '{"python":"%s","rust":"%s","docker":"%s"}' "$p" "$r" "$d"
"""


class InspectionTimeout(TimeoutError):
    """The activity inspector reached its own SSH deadline."""


def command(args, accepted=(0,), timeout=15):
    result = subprocess.run(args, capture_output=True, timeout=timeout,
                            creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0))
    if result.returncode not in accepted:
        if result.stderr.strip() == b"Inspection stopped: SSH inspection timed out after 30 seconds":
            raise InspectionTimeout
        raise ValueError("probe unavailable")
    return json.loads(result.stdout)


def win(script):
    return ["powershell.exe", "-NoProfile", "-NonInteractive", "-EncodedCommand",
            base64.b64encode(script.encode("utf-16le")).decode()]


def alias(value):
    if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]{0,62}", value):
        raise ValueError("expected an SSH alias")
    return value


def probe(name, settings):
    remote = [] if name == "north" else SSH+[alias(settings[name])]
    if name == "north":
        sample = command(win(LOCAL))
    else:
        script = settings["windows_probe" if name == "west" else "mac_probe"]
        args = [sys.executable, "-I", "-B", script]
        if name == "west":
            args.append(settings[name])
        sample = command(args+["--require-idle"], (0, 2), 38)
    prefix = ""
    if name == "west" and settings.get("rust_home"):
        folder = settings["rust_home"]
        if not re.fullmatch(r"[a-zA-Z]:[\\/][a-zA-Z0-9_ \\/.-]+", folder):
            raise ValueError("tool directory")
        prefix = f"$env:PATH='{folder}\\cargo\\bin;'+$env:PATH\n"
    try:
        tools = command(remote+([MAC] if name == "south" else win(prefix+WIN)), timeout=12)
    except (OSError, ValueError, subprocess.SubprocessError):
        tools = {}
    return project(name, sample, tools, int(time.time()))


def project(name, sample, tools, at):
    mac = name == "south"
    total = sample["ram_bytes" if mac else "ram_total_bytes"]
    free = sample["free_plus_inactive_bytes" if mac else "ram_free_bytes"]
    cpu = sample.get("busy_pct" if mac else "cpu_pct")
    if type(total) is not int or type(free) is not int or not 0 <= free <= total or total <= 0:
        raise ValueError("RAM")
    gate = sample.get("idle_gate_passed")
    busy = (bool(sample["active_or_unknown"] or sample["known_builds_or_benchmarks"])
            if mac else tools.get("busy"))
    if busy:
        gate, reason = False, "busy"
    elif name == "north":
        gate, reason = None, "controller"
    elif not mac and sample.get("activity") == "unknown":
        gate, reason = None, "unknown"
    elif busy is None:
        gate, reason = None, "unknown"
    elif gate is True:
        reason = "idle"
    elif mac:
        reasons = set(sample.get("defer", []))
        reason = next((key for key in ("power","memory","disk","cpu","display","idle")
                       if key in reasons), "unknown")
        reason = "activity" if reason == "idle" else reason
    else:
        reason = "activity" if sample.get("activity") == "active" else "unknown"
    return dict(at=at, cpu=round(cpu, 1) if type(cpu) in (float, int) else None,
                total=round(total/2**20), free=round(free/2**20), reason=reason,
                gate=gate, tools={k: tools.get(k, "unknown") for k in TOOLS}, job=None)


def presence(settings):
    if "peers" not in settings:
        return {}
    try:
        peers = json.loads(Path(settings["peers"]).read_bytes())
        ts = command([settings["tailscale"], "status", "--json"], timeout=8)
        if ts["BackendState"] == "Running":
            online = {item["ID"]: item["Online"] for item in ts["Peer"].values()}
            return dict(zip(("west", "south"), (online.get(peer) for peer in peers)))
    except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError):
        pass
    return {}


def failure_reason(error):
    if isinstance(error, InspectionTimeout):
        return "inspection-timeout"
    if isinstance(error, (subprocess.TimeoutExpired, TimeoutError)):
        return "collector-timeout"
    if isinstance(error, json.JSONDecodeError):
        return "invalid-json"
    if isinstance(error, (OSError, subprocess.SubprocessError)):
        return "process-error"
    return "probe-or-sample-rejected"


def collect(settings, previous, now=None, *, diagnostics=False):
    rows = {}
    with concurrent.futures.ThreadPoolExecutor(max_workers=3) as pool:
        tasks = {n: pool.submit(probe, n, settings) for n in NAMES}
        network = presence(settings)
        for name, task in tasks.items():
            try:
                row = task.result()
                dashboard.validate_sample(row)
                if name == "west" and "vm_check" in settings:
                    check = dict(row, vm_check=settings["vm_check"])
                    try:
                        dashboard.validate_sample(check)
                        row = check
                    except ValueError:
                        pass
                job = settings.get("jobs", {}).get(name)
                if job:
                    try:
                        with Path(job).open("rb") as stream:
                            raw = stream.read(4097)
                        if len(raw) > 4096:
                            raise ValueError("job size")
                        report = dict(row, job=json.loads(raw))
                        if report["job"] is not None and report["job"]["state"] in ("running", "waiting", "paused"):
                            if row["at"]-report["job"]["at"] >= 180:
                                report.update(reason="unknown", gate=None)
                            else:
                                report.update(reason="busy", gate=False)
                        dashboard.validate_sample(report)
                        row = report
                    except (ValueError, KeyError, TypeError, OSError):
                        row.update(reason="unknown", gate=None)
                rows[name] = dict(sample=row, reachable=True)
            except (ValueError, KeyError, OSError, TypeError, subprocess.SubprocessError) as error:
                # Never publish local diagnostics, stderr, aliases or exception details.
                if diagnostics:
                    print(int(time.time()), name, failure_reason(error), file=sys.stderr, flush=True)
                old = previous.get(name, {})
                rows[name] = dict(sample=old.get("sample"),
                                  reachable=False if network.get(name) is False else None)
    return dict(version=1, checked=int(time.time()) if now is None else now, machines=rows,
                studies=list(dashboard.STUDIES))


def write(path, data):
    raw = json.dumps(data, separators=(",", ":"), allow_nan=False).encode()
    if len(raw) > 4096:
        raise ValueError("status too large")
    with tempfile.NamedTemporaryFile(dir=path.parent, delete=False) as tmp:
        tmp.write(raw)
    try:
        os.replace(tmp.name, path)
    finally:
        Path(tmp.name).unlink(missing_ok=True)


def run(settings, output, once, *, diagnostics=False):
    previous = {}
    if output.exists():
        previous = dashboard.read_status(output)["machines"]
    while True:
        start = time.monotonic()
        result = collect(settings, previous, diagnostics=diagnostics)
        dashboard.validate_status(result)
        write(output, result)
        previous = result["machines"]
        if once:
            return
        time.sleep(max(1, 60 - (time.monotonic()-start)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("settings", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--once", action="store_true")
    cli.add_argument("--diagnostics", action="store_true",
                     help="Write only timestamp, fleet role and missed probe category to local stderr")
    args = cli.parse_args()
    run(json.loads(args.settings.read_bytes()), args.output, args.once, diagnostics=args.diagnostics)
