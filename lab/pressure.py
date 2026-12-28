"""Private, serial PostgreSQL pressure trials. Each receipt owns one fresh cluster."""
import argparse
from datetime import datetime, timezone
import gzip
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import time
import uuid

from . import evidence as e, history, slot, sql_trial as trial

IMAGE = "postgres@sha256:a3b48114862b375a73475637947e96ac529f8833eb805f85e9b3c7257e5f03e8"
SQL = e.ROOT / "bench/postgres"
MAX_SECONDS = 180
GIB = 1024**3


def schedule():
    """Order is part of the frozen protocol. A slot never spans physical hosts."""
    def pair(stage, condition, clients, index, left, right, base):
        seed = base + index
        for side in ([1, 0] if index % 2 else [0, 1]):
            mode, variant = (left, right)[side]
            yield dict(stage=stage, condition=condition, clients=clients, pair=index, side=side,
                       mode=mode, variant=variant, seed=seed)

    alone, fixed = ("alone", "stock"), ("fixed", "stock")
    cells = [(condition, c) for condition in trial.PAGES for c in (1, 8)]
    for stage, base in (("preflight", 54000), ("noise", 55000), ("primary", 56000)):
        for i in range(1 if stage == "preflight" else 5):
            for j, (condition, c) in enumerate(cells):
                yield from pair(stage, condition, c, i, alone, alone if stage == "noise" else fixed,
                                base+10*j)
    for i in range(5):
        yield from pair("confirm", "pressure", 8, i, alone, fixed, 57000)
    for i in range(5):
        yield from pair("mixed-noise", "pressure", 8, i, fixed, fixed, 58000)
    for i in range(5):
        for j, change in enumerate(("ram", "buffers", "serial_io", "light")):
            yield from pair(change, "pressure", 8, i, fixed, ("fixed", change), 59000+10*j)
    for i in range(5):
        yield from pair("continuous", "pressure", 8, i, alone, ("continuous", "stock"), 60000)
    for j, condition in enumerate(trial.PAGES):
        yield dict(stage="scan", condition=condition, clients=0, pair=0, side=0,
                   mode="scan", variant="stock", seed=61000+j)


def diagnostics():
    # Exploratory panels after the primary study. No shared controls.
    for stage, base, n, clients, left, right in (
            ("mixed-noise", 62000, 5, 8, "fixed", "fixed"),
            ("parallel", 62100, 5, 8, "fixed", "fixed"),
            ("preflight", 62200, 1, 1, "alone", "fixed"),
            ("noise", 62300, 5, 1, "alone", "alone"),
            ("load", 62400, 5, 1, "alone", "fixed")):
        for i in range(n):
            for side in (i % 2, 1 - i % 2):
                yield dict(stage=stage, condition="pressure", clients=clients, pair=i, side=side,
                           mode=(left, right)[side], variant="parallel" if stage=="parallel" and side else "stock",
                           seed=base+i, rate=8000 if clients==1 else trial.RATE)


def is_diagnostic(meta):
    return meta["schedule"] == e.digest(list(diagnostics()))


def params(task):
    env = trial.parameters(*(task[k] for k in ("condition", "clients", "seed", "mode", "variant")))
    return dict(env, RATE=task.get("rate", trial.RATE))


def utc():
    return datetime.now(timezone.utc).isoformat()


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    tmp = path.with_suffix(".tmp")
    with tmp.open("xb") as f:
        f.write(e.encode(data).encode())
        f.flush()
        os.fsync(f.fileno())
    e.require(not path.exists(), "immutable record")
    tmp.rename(path)


def source():
    return "cat >/tmp/lookup.sql <<'SQL'\n"+(SQL/"lookup.sql").read_text()+"\nSQL\n"+(SQL/"pressure.sh").read_text()


def identify():
    def output(*cmd):
        return subprocess.check_output(cmd, cwd=e.ROOT, timeout=20, text=True).strip()

    e.require(not output("git", "status", "--porcelain"), "unclean checkout")
    endpoint = output("docker", "context", "inspect", "--format", "{{.Endpoints.docker.Host}}")
    e.require(endpoint.startswith(("npipe:////./pipe/", "unix:///")) and not os.getenv("DOCKER_HOST"),
              "local Docker required")
    docker = json.loads(output("docker", "info", "--format", "{{json .}}"))
    arch = platform.machine().lower()
    native = {"amd64": "amd64", "x86_64": "amd64", "arm64": "arm64", "aarch64": "arm64"}
    image = output("docker", "image", "inspect", IMAGE, "--format", "{{.Os}}/{{.Architecture}}")
    e.require(docker["OSType"] == "linux" and str(docker["CgroupVersion"]) == "2"
              and docker["MemTotal"] >= 6*GIB and docker["NCPU"] >= 4
              and native[docker["Architecture"]] == native[arch] and image == "linux/"+native[arch],
              "native Linux cgroup v2 with sufficient capacity required")
    return dict(revision=output("git", "rev-parse", "HEAD"), source=e.digest(source()), image=IMAGE,
                platform=image, host=e.digest(platform.node()), os=platform.system(),
                docker=docker["ServerVersion"], kernel=docker["KernelVersion"], cpus=docker["NCPU"],
                memory=docker["MemTotal"], schedule=e.digest(list(schedule())))


def resources(root):
    # The disposable database has no WAL-heavy load and a fixed maximum footprint.
    e.require(shutil.disk_usage(root).free >= 16*GIB, "host storage")
    e.require(sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) < 4*GIB, "storage budget")
    if os.name == "nt":
        import ctypes
        status = (ctypes.c_ulonglong*8)()
        status[0] = 64
        e.require(ctypes.windll.kernel32.GlobalMemoryStatusEx(status) and status[2] >= 5*GIB,
                  "host memory")


def execute(folder, env):
    name = "andar-5a-"+uuid.uuid4().hex
    cap = str(env["CAP"])+"m"
    command = ["docker", "run", "--pull=never", "--rm", "-i", "--name", name,
               "--network", "none", "--user", "postgres", "--memory", cap,
               "--memory-swap", cap, "--cpus", "4", "--shm-size", "128m",
               "--tmpfs", "/tmp:rw,noexec,nosuid,size=64m,mode=1777", "--entrypoint", "timeout"]
    for k, v in env.items():
        command.extend(["-e", f"{k}={v}"])
    command += [IMAGE, "-k", "5", "150", "bash", "-es"]
    with (folder/"stderr.log").open("xb") as errors:
        try:
            result = subprocess.run(command, input=source().encode(), stdout=subprocess.PIPE,
                                    stderr=errors, timeout=MAX_SECONDS-5)
        except BaseException:
            subprocess.run(["docker", "stop", "-t", "2", name], timeout=10, stderr=errors)
            raise
    with gzip.open(folder/"raw.gz", "xb", compresslevel=3) as f:
        f.write(result.stdout)
    e.require(result.returncode == 0, "container failure")
    return trial.parse(result.stdout, env)


def verify_result(task, obs):
    rate = task.get("rate", trial.RATE)
    expected = "cached" if task["variant"] == "ram" else task["condition"]
    e.require(obs["condition"] == expected, "unverified residency")
    if task["stage"] == "preflight":
        e.require(obs["during"]["rate"] >= .90*rate and obs["during"]["wait99"] < 10000,
                  "insufficient headroom")
    if task["mode"] != "scan":
        e.require(obs["logged"] >= .95*rate*(trial.PRE+trial.SPAN+trial.POST),
                  "incomplete offered load")


def records(root, *, replay=False):
    meta = read(root/"study.json")
    extra = is_diagnostic(meta)
    jobs = list(diagnostics() if extra else schedule())
    e.require(meta["schedule"] == e.digest(jobs) and meta["image"] == IMAGE and
              meta["source"] == e.digest(source()), "study changed")
    pending, spent, chain = 0, 0, e.digest(meta)
    for number, folder in enumerate(sorted(root.glob("trial-*"))):
        e.require(folder.name == f"trial-{number:04d}", "journal gap")
        begin = read(folder/"start.json")
        task = jobs[pending]
        e.require(begin["previous"] == chain and begin["task"] == task, "trial binding")
        end = read(folder/"end.json") if (folder/"end.json").is_file() else None
        if end:
            e.require(end["start"] == e.digest(begin) and 0 < end["seconds"] <= MAX_SECONDS,
                      "invalid receipt")
            if end["state"] == "accepted":
                if replay:
                    raw = folder/"raw.gz"
                    e.require(e.file_hash([raw]) == end["raw"], "raw checksum")
                    with gzip.open(raw) as f:
                        obs = trial.parse(f.read(), params(task))
                    verify_result(task, obs)
                    e.require(e.digest(obs) == e.digest(end["result"]), "replay mismatch")
                pending += 1
            else:
                e.require(end["state"] == "excluded", "invalid state")
            chain = e.digest(end)
        else:
            chain = e.digest(begin)
        spent += end["seconds"] if end else MAX_SECONDS
        e.require(spent <= (3 if extra else 22)*3600, "time budget")
        yield number, task, begin, end, pending, spent, chain


def run(root, limit, retry, extra=False):
    root.mkdir(exist_ok=True, parents=True)
    with history.single_worker(root), slot.exclusive():
        identity = identify()
        jobs = list(diagnostics() if extra else schedule())
        if extra:
            identity["schedule"] = e.digest(jobs)
        path = root/"study.json"
        if not path.exists():
            save(path, identity)
        e.require(read(path) == identity, "resume on original environment")
        pending, spent, number, chain = 0, 0, 0, e.digest(identity)
        for index, _, begin, end, pending, spent, chain in records(root):
            number = index+1
            if end is None:
                age = (datetime.now(timezone.utc)-datetime.fromisoformat(begin["at"])).total_seconds()
                e.require(age >= MAX_SECONDS, "allow interrupted container to exit")
        if number and (not end or end["state"] == "excluded"):
            e.require(retry == number-1, "review exclusion before explicit retry")
        while pending < len(jobs) and (limit is None or pending < limit):
            if (root/"paused").exists():
                print("Paused before next trial")
                return
            resources(root)
            e.require(spent+MAX_SECONDS <= (3 if extra else 22)*3600, "time budget")
            if extra:
                e.require(sum(p.stat().st_size for p in root.rglob("*") if p.is_file()) < 496*2**20,
                          "diagnostic storage")
            task = jobs[pending]
            folder = root/f"trial-{number:04d}"
            folder.mkdir()
            start = time.perf_counter()
            begin = dict(previous=chain, task=task, at=utc())
            save(folder/"start.json", begin)
            print(number, task["stage"], task["condition"], task["clients"], task["mode"], flush=True)
            try:
                obs = execute(folder, params(task))
                verify_result(task, obs)
                result = dict(state="accepted", raw=e.file_hash([folder/"raw.gz"]), result=obs)
            except Exception as exc:
                result = dict(state="excluded", reason=str(exc) if isinstance(exc, e.Invalid)
                              else type(exc).__name__)
            result.update(at=utc(), seconds=time.perf_counter()-start, start=e.digest(begin))
            save(folder/"end.json", result)
            e.require(result["state"] == "accepted", result.get("reason"))
            pending += 1
            spent += result["seconds"]
            chain = e.digest(result)
            number += 1
        print("Verified members", pending, "of", len(jobs))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("action", choices=["run", "verify", "rest", "wake", "status"])
    parser.add_argument("root", type=Path)
    parser.add_argument("--limit", type=int)
    parser.add_argument("--retry", type=int)
    parser.add_argument("--diagnostics", action="store_true")
    args = parser.parse_args()
    if args.action == "run":
        run(args.root, args.limit, args.retry, args.diagnostics)
    elif args.action == "rest":
        args.root.joinpath("paused").touch()
    elif args.action == "wake":
        args.root.joinpath("paused").unlink(missing_ok=True)
    else:
        plan = diagnostics if is_diagnostic(read(args.root/"study.json")) else schedule
        status = dict(accepted=0, exclusions=0, pending=0, planned=len(list(plan())))
        for _, task, begin, end, count, elapsed, digest in records(args.root, replay=args.action == "verify"):
            status.update(accepted=count, seconds=elapsed, digest=digest, stage=task["stage"])
            if end is None:
                age = (datetime.now(timezone.utc)-datetime.fromisoformat(begin["at"])).total_seconds()
                if age < MAX_SECONDS:
                    status["pending"] += 1
                    continue
            status["exclusions"] += int(not end or end["state"] != "accepted")
        print(e.encode(status))


if __name__ == "__main__":
    main()
