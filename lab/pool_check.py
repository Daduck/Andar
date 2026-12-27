"""Loopback system check. Simulated physical groups, real TLS, workers and local journals."""

import argparse
from contextlib import closing, ExitStack
import json
from pathlib import Path
import socket
import subprocess
import sys
import tempfile
import time

from . import agent, evidence as e, history as h, pilot, public, transport
from .check import check, stop, wait_until


def exercise(root, buffered=False):
    # A disconnected worker cannot renew. Allow time for all eight jobs,
    # a failed delivery and restarting both CLIs on a busy test machine.
    ttl = 45
    coordinator = root / "pool"
    left, right = root / "left", root / "right"
    with socket.socket() as sock:
        sock.bind(("127.0.0.1", 0))
        port = str(sock.getsockname()[1])

    def command(path, *args):
        return [sys.executable, "-m", "lab.pool", "--root", path, *args]

    def cli(path, *args):
        return subprocess.check_output(command(path, *args), timeout=180)

    def start(path, *args):
        proc = subprocess.Popen(command(path, *args), stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        stack.callback(stop, proc)
        return proc

    def serve():
        proc = start(coordinator, "serve")
        check(proc.stdout.readline().strip() == b"Private pool ready", "TLS listener")
        return proc

    def finish(proc, success=True):
        out = proc.communicate(timeout=180)[0]
        check((proc.returncode == 0) == success, out.decode(errors="replace")[-600:])

    def definition(name, seeds):
        cfg = json.loads((e.ROOT / "experiments/local.json").read_bytes())
        cfg.update(campaign=name, profile="tiny", seeds=seeds)
        if name == "drop":
            # Keep the lost worker fenced briefly so it can later take over a different task.
            cfg["limits"]["seconds"] = 10
        if name == "file-protect":
            from .endurance import diagnostic
            cfg = diagnostic()
        if name == "file-control":
            from .study import definition
            cfg = definition("repeat") | dict(profile="tiny", campaign=name, depths=[1])
        path = root / (name + ".json")
        path.write_text(e.encode(cfg), encoding="utf-8")
        return path

    with ExitStack() as stack:
        cli(coordinator, "init", "--port", port, "--ttl", str(ttl), "--disk-mib", "8192",
            "--seconds", "14400", "--cpu-seconds", "240000", "--trials", "2000")
        server = serve()
        db = stack.enter_context(closing(h.connect(coordinator)))

        def count(sql):
            return db.execute("SELECT count(*) FROM " + sql).fetchone()[0]

        repeat = definition("replica", [42])
        first = definition("original", [42])
        lost = definition("drop", list(range(8)))
        offline = definition("offline", list(range(8, 16)))
        delayed = definition("delayed", list(range(16, 24)))
        allowed = [first, repeat, lost, offline, delayed]
        if buffered:
            allowed.append(definition("file-control", [42]))
            guard = definition("file-protect", [42])
            allowed.insert(0, guard)
        policy = ["--allow", *allowed, "--lanes", "17", "--memory-mib", "2048" if buffered else "768"]
        cli(coordinator, "invite", "left", "--group", "test-left")
        cli(left, "enroll", coordinator / "left.invite", *policy)
        request = cli(right, "request").decode().strip()
        pin = cli(coordinator, "approve", "right", "--group", "test-right",
                  "--request", request).decode().strip()
        join = ["join", "right", "--host", "127.0.0.1", "--port", port, "--pin"]
        finish(start(right, *join, "0"*64, *policy), success=False)
        check(not (right / "enrolling.json").exists(), "pin precedes enrollment")
        cli(right, *join, pin, *policy)
        cli(coordinator, "queue", first, "--target", "left")
        cli(coordinator, "queue", repeat, "--target", "right")
        cli(left, "rest")
        check(b"paused" in cli(left, "work", "--once"), "local pause")
        cli(left, "wake")
        workers = [start(w, "work", "--once") for w in (left, right)]
        for proc in workers:
            finish(proc)
        check(count("leases WHERE state='accepted'") == 2, "replica")
        scores = [h.History(db, name).latest[0]["payload"]["scores"] for name in ("original", "replica")]
        check(scores[0] == scores[1], "replay")
        client = agent.read(left / "worker.json")
        raw = agent.read(left / "job-original-1/outbox.json")
        for status in ("duplicate", "conflict"):
            reply = transport.call(client, "submit", name="original", gen=1, proof=raw)
            check(reply["status"] == status, "duplicate protection")
            raw["size"] += 1
        cli(coordinator, "queue", offline)
        work = start(left, "work", "--once")
        wait_until(lambda: (left / "job-offline-1/lease.json").exists())
        stop(server)
        finish(work, False)
        check((left / "job-offline-1/outbox.json").exists(), "missing outbox")
        server = serve()
        cli(left, "work", "--once")
        check(count("leases WHERE name='offline' AND state='accepted'") == 1, "reconnect")
        cli(coordinator, "queue", lost)
        work = start(left, "work", "--once")
        wait_until(lambda: (left / "job-drop-1/lease.json").exists())
        stop(work)
        stop(server)
        expiry = db.execute("SELECT expires FROM leases WHERE name='drop'").fetchone()[0]
        wait_until(lambda: time.time() > expiry, timeout=ttl + 30)
        server = serve()
        cli(right, "work", "--once")
        cli(left, "work", "--once")
        check(count("leases WHERE name='drop' AND state='expired'") == 1 and
              count("leases WHERE name='drop' AND gen=2 AND state='accepted'") == 1 and
              count("ledger WHERE name='drop' AND state='late'") == 1, "reassignment")
        if buffered:
            cli(coordinator, "queue", allowed[-1], "--target", "right")
            cli(right, "work", "--once")
            check(count("leases WHERE name='file-control' AND state='accepted'") == 1, "file pairs")
            cli(coordinator, "queue", guard)
            cli(right, "work", "--once")
            check(count("leases WHERE name='file-protect' AND state='accepted'") == 1, "v4")
            check(not list((right / "job-file-protect-1").rglob("pages.andar")), "scratch released")
        # Unlike a killed worker, an offline worker can finish and retain a full receipt.
        cli(coordinator, "queue", delayed)
        work = start(right, "work", "--once")
        wait_until(lambda: (right / "job-delayed-1/lease.json").exists())
        stop(server)
        finish(work, False)
        outbox = right / "job-delayed-1/outbox.json"
        original = agent.read(outbox)
        check(original["state"] == "finished" and len(original["rows"]) == 8, "offline completion")
        cutoff = db.execute("SELECT max(fence) FROM leases WHERE name='drop'").fetchone()[0]
        expiry = db.execute("SELECT expires FROM leases WHERE name='delayed'").fetchone()[0]
        wait_until(lambda: time.time() > max(cutoff, expiry), timeout=ttl + 30)
        server = serve()
        cli(left, "work", "--once")
        before = h.events(db, "delayed")
        accepted = db.execute("SELECT * FROM leases WHERE name='delayed' AND state='accepted'").fetchone()
        check(accepted and accepted["gen"] == 2, "retry")
        cli(right, "work", "--once")
        check(agent.read(outbox.with_name("ack.json")) == dict(status="late", counted=False)
              and h.events(db, "delayed") == before and count(
                  "events WHERE campaign='delayed' AND state='accepted'") == 8, "late score")
        check(db.execute("SELECT digest FROM ledger WHERE name='delayed' AND state='late'").fetchone()[0]
              == e.digest(original), "lost original receipt binding")
        pilot.check_failover(db, "delayed", accepted, "right")
        cli(coordinator, "revoke", "left")
        finish(start(left, "work", "--once"), False)
        stop(server)
        snapshot = public.publish(coordinator)
        check(snapshot == public.publish(coordinator), "rebuild")
        for secret in (client["token"], client["info"]["identity"]["host"], "127.0.0.1", str(root)):
            check(secret.encode() not in snapshot, "private data")
        print("PASS: loopback replication, disconnect, outbox, loss, expiry, retry, completed late delivery, duplicate, conflict, revocation")


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--buffered", action="store_true")
    cli.add_argument("--keep", type=Path)
    args = cli.parse_args()
    if args.keep:
        args.keep.mkdir(parents=True)
        exercise(args.keep, args.buffered)
    else:
        with tempfile.TemporaryDirectory() as tmp:
            exercise(Path(tmp), args.buffered)
