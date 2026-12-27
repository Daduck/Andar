"""Foreground pull worker with a private durable outbox and a local cutoff."""

from contextlib import closing
from datetime import datetime, timezone
import http.client
import json
import os
import secrets
import shutil
import subprocess
import sys
import threading
import time

from . import evidence as e, fleet, history as h, receipt, runner
from .transport import call, save

DISCONNECTED = (OSError, http.client.HTTPException)


def read(path):
    return json.loads(path.read_bytes())


def window(hours, now=None):
    start, stop = hours
    if (start, stop) == (0, 24):
        return 86400
    now = now or datetime.now(timezone.utc)
    t = now.hour * 3600 + now.minute * 60 + now.second
    duration = ((stop - start) % 24 or 24) * 3600
    return max(0, duration - (t - start * 3600) % 86400)


def ram_mib():
    if os.name == "nt":
        import ctypes
        m = (ctypes.c_ulonglong * 8)(64)
        e.require(ctypes.windll.kernel32.GlobalMemoryStatusEx(m), "memory-probe")
        return m[1] // h.MIB
    if sys.platform == "darwin":
        return int(subprocess.check_output(["/usr/sbin/sysctl", "-n", "hw.memsize"], timeout=5)) // h.MIB
    return os.sysconf("SC_PHYS_PAGES") * os.sysconf("SC_PAGE_SIZE") // h.MIB


def enroll(root, invitation, definitions, caps):
    root.mkdir(exist_ok=True, parents=True, mode=0o700)
    path = root / "worker.json"
    pending = root / "enrolling.json"
    e.require(not path.exists(), "worker already configured")
    client = read(invitation)
    code = client.pop("code")
    identity = e.identity()
    e.require(receipt.revision(identity) == client.pop("revision"), "build")
    allowed, layers = [], set()
    for path_in in definitions:
        cfg = read(path_in)
        h.validate(cfg)
        allowed.append(e.digest(cfg))
        layers.add(cfg["layer"])
    caps.update(allowed=allowed, layers=sorted(layers), ram=ram_mib(), cpus=os.cpu_count())
    e.require(caps["memory_mib"] <= caps["ram"] and all(fleet.fits(read(p), caps) for p in definitions),
              "local limits below requested definition")
    client.update(info=dict(identity=identity, caps=caps))
    if pending.exists():
        saved = read(pending)
        client["token"] = saved["token"]
        e.require(client == saved, "pending enrollment differs")
    else:
        client["token"] = secrets.token_urlsafe(32)
        save(pending, client)
    try:
        # A previous response may have been lost after the token committed.
        call(client, "idle")
    except e.Invalid:
        call(client, "enroll", code=code, info=client["info"])
    os.replace(pending, path)
    print("enrolled")


def beat(client, directory, lease, stop):
    name = lease["name"]
    with closing(h.connect(directory)) as db:
        while not stop.wait(lease["ttl"] / 4):
            try:
                progress = db.execute("SELECT count(*) FROM events WHERE state='accepted'").fetchone()[0]
                reply = call(client, "beat", name=name, gen=lease["gen"], progress=progress)
                if reply["status"] == "active":
                    continue
            except DISCONNECTED:
                continue
            except e.Invalid:
                pass
            try:
                h.control(db, name, "cancel")
            except e.Invalid:
                pass
            break


def deliver(client, directory, *, defer=False):
    if (directory / "ack.json").exists():
        return
    lease = read(directory / "lease.json")
    path = directory / "outbox.json"
    if not path.exists():
        with closing(h.connect(directory)) as db:
            proof = dict(state="lost")
            if h.events(db, lease["name"]):
                local = h.History(db, lease["name"])
                if local.control in h.STOPS:
                    trial = directory / lease["name"]
                    if local.config["version"] == 4 and local.control == "finished":
                        # Only the fresh synthetic page fixture is scratch. Retain all
                        # member outputs, traces, oracle, manifest and source digest.
                        pages = trial / "0-1" / "source" / "pages.andar"
                        if pages.exists():
                            e.require(pages.resolve().is_relative_to(directory.resolve())
                                      and not pages.is_symlink()
                                      and e.file_hash([pages]) == local.latest[0]["payload"]["source"]["sha256"],
                                      "snapshot")
                            pages.unlink()
                    proof = receipt.pack(local, runner.footprint(trial))
            save(path, proof)
    if defer:
        return
    result = call(client, "submit", name=lease["name"], gen=lease["gen"], proof=read(path))
    save(directory / "ack.json", result)
    print(lease["name"], lease["gen"], result["status"], flush=True)


def cycle(root, client, *, defer=False):
    caps = client["info"]["caps"]
    for path in sorted(root.glob("job-*/lease.json")):
        deliver(client, path.parent)
    free = min(caps["disk_mib"] - (runner.footprint(root) + h.MIB - 1) // h.MIB,
               shutil.disk_usage(root).free // h.MIB - 32)
    seconds = window(caps["hours"])
    if (root / "paused").exists() or not seconds:
        return call(client, "idle")["status"]
    start = time.monotonic()
    lease = call(client, "claim", free=free, window=seconds)
    if lease["status"] != "active":
        return lease["status"]
    cfg = lease["config"]
    h.validate(cfg)
    e.require(fleet.fits(cfg, caps) and lease["name"] == cfg["campaign"]
              and type(lease["gen"]) is int and 0 < lease["gen"] <= 6
              and 4 <= lease["ttl"] <= 600 and cfg["limits"]["disk_mib"] <= free
              and cfg["limits"]["seconds"] + 15 <= seconds, "local policy")
    deadline = start + cfg["limits"]["seconds"] + 10
    directory = root / f'job-{cfg["campaign"]}-{lease["gen"]}'
    directory.mkdir()
    save(directory / "lease.json", lease)
    with closing(h.connect(directory)) as db:
        stop = threading.Event()
        thread = threading.Thread(target=beat, args=(client, directory, lease, stop), daemon=True)
        try:
            h.create(db, cfg)
            plan = h.History(db, cfg["campaign"]).plan
            e.require(plan["identity"] == client["info"]["identity"]
                      and e.digest(plan) == lease["series"], "identity")
            thread.start()
            runner.run(db, directory, cfg["campaign"], deadline=deadline)
            deliver(client, directory, defer=defer)
        finally:
            stop.set()
            if thread.ident:
                thread.join()
    return "delivered"


def run(root, once, until=None):
    client = read(root / "worker.json")
    with h.single_worker(root):
        previous = None
        while True:
            if until:
                acks = [read(p) for p in root.glob("job-*/ack.json")]
                e.require(all(a.get("counted") is True for a in acks), "unaccepted campaign")
                if len(acks) >= until:
                    print("All local campaigns accepted", flush=True)
                    return
            try:
                status = cycle(root, client)
            except DISCONNECTED:
                if once:
                    raise
                status = "offline"
            if status != previous:
                print(status, flush=True)
                previous = status
            if once or status == "stop":
                return
            # Keep short matched batches from missing each other's dispatch.
            # Return to normal polling for the longer buffered campaigns.
            if until and len(acks) < 10 and status != "offline":
                time.sleep(.25)
            else:
                time.sleep(1 if status == "delivered" else 3)
