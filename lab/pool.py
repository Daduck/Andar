"""Operator and worker commands for a private AndarDB pool."""

import argparse
import hashlib
import secrets
import ssl
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import subprocess
import time

from . import agent, evidence as e, fleet, history as h, receipt, transport


def parser():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--root", type=Path, required=True)
    commands = cli.add_subparsers(dest="action", required=True)
    init = commands.add_parser("init")
    init.add_argument("--host", default="127.0.0.1")
    init.add_argument("--port", type=int, default=8766)
    init.add_argument("--ttl", type=int, default=30)
    for action in ("serve", "status", "rest", "wake"):
        commands.add_parser(action)
    for action in ("pause", "resume", "cancel", "revoke"):
        commands.add_parser(action).add_argument("name")
    commands.add_parser("request")
    approve = commands.add_parser("approve")
    approve.add_argument("alias")
    approve.add_argument("--group", required=True)
    approve.add_argument("--request", required=True)
    invite = commands.add_parser("invite")
    invite.add_argument("alias")
    invite.add_argument("--group", required=True)
    queue = commands.add_parser("queue")
    queue.add_argument("definition", type=Path)
    queue.add_argument("--target")
    queue.add_argument("--os", choices=("linux", "windows", "macos"))
    queue.add_argument("--arch", choices=("x86_64", "aarch64"))
    queue.add_argument("--retries", type=int, default=1)
    enroll = commands.add_parser("enroll")
    enroll.add_argument("invitation", type=Path)
    join = commands.add_parser("join")
    join.add_argument("alias")
    join.add_argument("--host", required=True)
    join.add_argument("--pin", required=True)
    join.add_argument("--port", type=int, default=8766)
    for worker in (enroll, join):
        worker.add_argument("--allow", type=Path, nargs="+", required=True)
        worker.add_argument("--lanes", type=int, default=2)
        worker.add_argument("--memory-mib", type=int, default=512)
        worker.add_argument("--hours", type=int, nargs=2, default=[0, 24], metavar=("START", "END"))
    for cmd in (init, enroll, join):
        for k, default in zip(fleet.UNITS, [3600, 36000, 500, 4096]):
            cmd.add_argument("--" + k.replace("_", "-"), type=int, default=default)
    commands.add_parser("work").add_argument("--once", action="store_true")
    return cli


def fingerprint(cert):
    return hashlib.sha256(ssl.PEM_cert_to_DER_cert(cert)).hexdigest()


def invitation(args):
    # Retrieve public bytes only. Pin before constructing any message.
    host = transport.address(args.host)
    cert = ssl.get_server_certificate((host, args.port), timeout=5)
    e.require(fingerprint(cert) == args.pin, "certificate fingerprint mismatch")
    path = args.root / "request.json"
    code = agent.read(path)["code"]
    transport.save(path, dict(host=host, port=args.port, cert=cert, code=code,
                              alias=fleet.label(args.alias), revision=receipt.revision(e.identity())))
    return path


def operator(args):
    action, root = args.action, args.root
    if action == "request":
        root.mkdir(parents=True, mode=0o700)
        code = secrets.token_urlsafe(32)
        transport.save(root / "request.json", dict(code=code))
        print(e.digest(code))
        return
    if action in ("init", "enroll", "join"):
        budget = {k: getattr(args, k) for k in fleet.UNITS}
        e.require(all(0 < n <= 10**8 for n in budget.values()), "limits")
    if action in ("enroll", "join"):
        start, end = args.hours
        e.require(0 <= start < 24 and 0 <= end <= 24 and start != end, "hours")
        caps = dict(**budget, memory_mib=args.memory_mib, lanes=args.lanes, hours=args.hours)
        path = args.invitation if action == "enroll" else invitation(args)
        agent.enroll(root, path, args.allow, caps)
        if action == "join":
            path.unlink()
        return
    if action == "work":
        return agent.run(root, args.once)
    if action in ("rest", "wake"):
        e.require((root / "worker.json").is_file(), "not a worker")
        if action == "rest":
            (root / "paused").touch()
        else:
            (root / "paused").unlink(missing_ok=True)
        return
    if action == "init":
        e.require(4 <= args.ttl <= 600 and 1024 <= args.port <= 65535)
        e.require(not root.exists() or not any(root.iterdir()), "use a fresh coordinator root")
        root.mkdir(exist_ok=True, parents=True, mode=0o700)
        revision = receipt.revision(e.identity())
        transport.provision(root, args.host)
        options = dict(budget=budget, host=args.host, port=args.port, ttl=args.ttl, revision=revision)
        with closing(fleet.connect(root)) as db:
            db.execute("INSERT INTO pool VALUES(1,?)", (e.encode(options),))
        return
    e.require((root / "server.key").is_file(), "not a coordinator")
    with closing(fleet.connect(root)) as db:
        options = fleet.settings(db)
        if action == "serve":
            return transport.serve(root, options)
        if action == "queue":
            spec = receipt.prepare(agent.read(args.definition))
            spec["platform"] = {k: getattr(args, k) for k in ("os", "arch") if getattr(args, k)}
        with h.transaction(db):
            fleet.expire(db, time.time())
            if action == "invite":
                code = fleet.invite(db, args.alias, args.group)
                path = root / (args.alias + ".invite")
                transport.save(path, dict(host=options["host"], port=options["port"], code=code,
                                          alias=args.alias, revision=options["revision"],
                                          cert=(root / "server.pem").read_text(encoding="ascii")))
                print(path)
            elif action == "approve":
                fleet.approve(db, args.alias, args.group, args.request)
                print(fingerprint((root / "server.pem").read_text(encoding="ascii")))
            elif action == "queue":
                fleet.queue(db, spec, args.target, args.retries)
            elif action == "status":
                for query in ("SELECT alias,physical,revoked,seen,activity FROM workers",
                              "SELECT name,target,state FROM tasks",
                              "SELECT name,gen,alias,state,progress,expires FROM leases"):
                    for row in db.execute(query):
                        print(e.encode(dict(row)))
                print(e.encode(dict(remaining=fleet.remaining(db))))
            else:
                fleet.control(db, action, args.name)


def main():
    if os.name != "nt":
        os.umask(0o077)
    cli = parser()
    try:
        operator(cli.parse_args())
    except KeyboardInterrupt:
        return
    except (ValueError, KeyError, TypeError, OSError, sqlite3.Error, subprocess.SubprocessError) as exc:
        cli.error(str(exc))


if __name__ == "__main__":
    main()
