"""Exercise the real CLI and read-only server after a clean release build."""

from contextlib import closing
import json
from pathlib import Path
import sqlite3
import subprocess
import sys
import tempfile
import time
from urllib.error import HTTPError, URLError
from urllib.request import Request, urlopen

from . import evidence as e


def check(ok, message):
    if not ok:
        raise RuntimeError(message)


def wait_until(predicate, timeout=60):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        try:
            if predicate():
                return
        except (URLError, ConnectionError):
            pass
        time.sleep(0.05)
    raise RuntimeError("check timed out")


def stop(process):
    if process.poll() is None:
        process.kill()
    process.wait(timeout=10)


def exercise(root):
    prefix = [sys.executable, "-m", "lab", "--root", str(root)]

    def cli(*args):
        return subprocess.check_output(prefix + list(args), timeout=90)

    def init(name, **limits):
        definition = json.loads((e.ROOT / "experiments/local.json").read_bytes())
        definition["campaign"] = name
        definition["limits"].update(limits)
        file = root / (name + ".json")
        file.write_text(e.encode(definition), encoding="utf-8")
        cli("init", file)

    def serve(port):
        server = subprocess.Popen(prefix + ["serve", "--port", port], stdout=subprocess.PIPE,
                                  text=True)
        address = server.stdout.readline().strip()
        check(address.startswith("http://127.0.0.1:"), "server failed to start")
        return server, address

    init("restart")
    web, url = serve("0")

    def snapshot():
        with urlopen(url + "progress.json", timeout=5) as response:
            return response.read()

    def visible():
        return json.loads(snapshot())["campaigns"][0]["attempts"]

    def current():
        with closing(sqlite3.connect(root / "history.sqlite")) as db:
            return db.execute("SELECT state,job FROM events ORDER BY seq DESC LIMIT 1").fetchone()

    try:
        wait_until(lambda: visible() == [])
        worker = subprocess.Popen(prefix + ["run", "restart"])
        try:
            wait_until(lambda: current() == ("running", 1))
        finally:
            stop(worker)
        cli("pause", "restart")
        # A detached child may finish its private folder, but cannot submit a score.
        cli("run", "restart")
        wait_until(lambda: [a["state"] for a in visible()] == ["accepted", "interrupted"])
        stop(web)
        resumed = json.loads(cli("resume", "restart").splitlines()[-1])
        check((resumed["state"], resumed["accepted"], resumed["trials"]) == ("finished", 8, 9),
              "incorrect restart accounting")
        web, again = serve(url.split(":")[-1].strip("/"))
        check(again == url, "address changed")
        wait_until(lambda: len(visible()) == 9)
        rows = visible()
        accepted = [a for a in rows if a["state"] == "accepted"]
        check(sorted(a["job"] for a in accepted) == list(range(8)), "missing or duplicate scores")
        mixed = [s["delta"] for s in accepted[0]["scores"] if s["workload"] == "mixed"]
        check(min(mixed) < 0 < max(mixed), "missing win or regression")
        before = snapshot()
        stop(web)
        cli("export")
        check((root / "progress.json").read_bytes() == before, "non-repeatable export")
        web, _ = serve(url.split(":")[-1].strip("/"))
        wait_until(lambda: snapshot() == before)
        for route, method in [("history.sqlite", "GET"), ("restart/0-1/run/run.json", "GET"),
                              ("../Cargo.lock", "GET"), ("progress.json", "POST")]:
            try:
                urlopen(Request(url + route, method=method), timeout=5)
            except HTTPError as exc:
                check(exc.code in (404, 501), "unexpected HTTP result")
            else:
                raise RuntimeError("unexpected route")
        init("limit", trials=1)
        limited = json.loads(cli("run", "limit").splitlines()[-1])
        check(limited["state"] == "exhausted" and limited["accepted"] == 1, "trial cap")
        init("disk", disk_mib=1)
        full = json.loads(cli("run", "disk"))
        check(full["state"] == "exhausted" and full["trials"] == 0, "storage cap")
        init("cancelled")
        worker = subprocess.Popen(prefix + ["run", "cancelled"])
        try:
            wait_until(lambda: current() == ("running", 0))
            cli("cancel", "cancelled")
            check(worker.wait(timeout=10) == 0, "cancel failed")
        finally:
            stop(worker)
        wait_until(lambda: json.loads(snapshot())["campaigns"][-1]["state"] == "cancel")
        check(json.loads(snapshot())["campaigns"][-1]["attempts"][-1]["state"] == "cancelled",
              "cancelled job still counted")
        print("Verified crash, pause, recovery, same URL, replay, both signs, limits and cancellation.")
    finally:
        stop(web)


if __name__ == "__main__":
    (e.ROOT / "runs").mkdir(exist_ok=True)
    with tempfile.TemporaryDirectory(dir=e.ROOT / "runs") as tmp:
        exercise(Path(tmp))
