"""Fresh native 4g comparison. The operator controls the study, never the private pool."""
import argparse
from contextlib import closing
import hashlib
import json
import os
from pathlib import Path
import platform
import shutil
import subprocess
import sys
import tempfile
import time

from check import invoke, require
from order import decode, prepare, WARM, POLICY

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1]))
from lab import evidence as e, history, language, slot

SEEDS = dict(diagnostic=42, development=921011, confirmation=931021)


def member(command, cwd, deadline):
    if sys.platform != "win32":
        import resource
        before = resource.getrusage(resource.RUSAGE_CHILDREN)
    left = deadline-time.monotonic()
    require(left > 0, "deadline")
    with subprocess.Popen(command, cwd=cwd, stdout=subprocess.PIPE,
                          env=dict(os.environ, ANDAR_JOB="local-language-study")) as p:
        try:
            raw = p.communicate(timeout=min(60, left))[0]
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
            raise
        require(p.returncode == 0, "member failed")
        if sys.platform == "win32":
            import ctypes as c
            times = [c.c_ulonglong() for _ in range(4)]
            require(c.windll.kernel32.GetProcessTimes(c.c_void_p(int(p._handle)),
                    *(c.byref(t) for t in times)), "CPU")
            cpu = (times[2].value+times[3].value)/10_000_000
        else:
            after = resource.getrusage(resource.RUSAGE_CHILDREN)
            cpu = after.ru_utime+after.ru_stime-before.ru_utime-before.ru_stime
    return raw, cpu


def blood_metrics(raw, trace, depth, slots):
    meta, samples, _ = decode(raw, trace, depth, False)
    times = ([], [])
    reads = hits = 0
    start, stop = None, 0
    for i, (code, a, b) in enumerate(samples[WARM:], WARM):
        db = trace[44+i*16+4]-1
        times[db].append(b-a)
        if db:
            start = a if start is None else min(start, a)
            stop = max(stop, b)
        reads += code != 1 and code != 65539
        hits += code == 1
    for values in times:
        values.sort()

    def quantile(xs, n):
        return xs[(n*len(xs)+99)//100-1] if xs else 0

    return dict(slots=slots, bytes=meta["cache_bytes"], overlap=meta["overlap"],
                values=dict(requests_per_second=(len(samples)-WARM)/meta["seconds"],
                            A_p50_ns=quantile(times[0], 50), A_p95_ns=quantile(times[0], 95),
                            A_p99_ns=quantile(times[0], 99), B_p99_ns=quantile(times[1], 99),
                            scan_seconds=(stop-start)/1e9 if start is not None else None,
                            peak_rss_bytes=meta["peak_rss_bytes"], file_bytes=reads*8200,
                            cache_hits=hits))


def rust_metrics(raw, trace, depth, slots):
    r = json.loads(raw)
    require(r["depth"] == depth and r["policy"] == POLICY and r["slots"] == slots
            and r["all"]["requests"] == (len(trace)-44)//16-WARM
            and r["A"]["requests"] == 100000 and not r["errors"] and not r["timeouts"], "Rust member")
    return dict(slots=slots, bytes=r["cache_bytes"], overlap=None,
                values=dict(requests_per_second=r["all"]["requests_per_second"],
                            A_p50_ns=r["A"]["p50_ns"], A_p95_ns=r["A"]["p95_ns"],
                            A_p99_ns=r["A"]["p99_ns"], B_p99_ns=r["B"]["p99_ns"],
                            scan_seconds=r["scan_seconds"], peak_rss_bytes=r["peak_rss_bytes"],
                            file_bytes=r["all"]["file_bytes"], cache_hits=r["all"]["cache_hits"]))


def run(args):
    bench, rust, blood = (p.resolve(strict=True) for p in (args.bench, args.rust, args.blood))
    require(shutil.disk_usage(args.out.parent).free >= 2 << 30, "disk")
    require(0 < args.seconds <= 4800, "time")
    version = subprocess.check_output(["blood", "--version"], text=True).split()[1]
    require(version == "0.0.25", "toolchain")
    build = json.loads(invoke(bench, HERE, "identity"))
    require(not build["dirty"] and build["profile"] == "release", "Rust release")
    meta = dict(study=args.study, rust=build["rustc"].split()[1], blood=version,
                bench=e.file_hash([bench]), oracle=e.file_hash([rust]), candidate=e.file_hash([blood]),
                implementation=e.file_hash(sorted((HERE/"src").glob("*.blood"))),
                host=e.digest([os.name, os.cpu_count(), sys.platform, platform.node()]),
                start=time.time(), budget=args.seconds)
    require(meta["bench"] == build["binary_sha256"], "binary")
    seed = SEEDS[args.study]
    args.out.mkdir()
    with closing(history.connect(args.out)) as db, tempfile.TemporaryDirectory(dir=args.out.resolve()) as tmp:
        db.execute("CREATE TABLE native(seq INTEGER PRIMARY KEY, data TEXT NOT NULL)")
        db.execute("INSERT INTO native VALUES(0,?)", (e.encode(meta),))
        deadline = time.monotonic()+args.seconds
        root = Path(tmp) / "snapshot"
        invoke(bench, Path(tmp), "__prepare", root, "small", seed, "--snapshot")
        for workload, depth in language.cells(args.study):
            require(deadline-time.monotonic() > 60, "remaining budget")
            trace, order, pre = prepare(root, bench, rust, blood, seed, workload, depth)
            (args.out / f"{workload}-{depth}.bin").write_bytes(order)
            slots = pre["slots"]
            rows = []
            for stage, pair, side, engine in language.schedule():
                if engine == "rust":
                    command = [bench, "__epochs", root, str(seed), POLICY, str(depth), workload, "1", "0"]
                    metrics = rust_metrics
                else:
                    command = [blood, "measure", POLICY, str(slots), str(depth)]
                    metrics = blood_metrics
                raw, cpu = member(command, root, deadline)
                result = metrics(raw, trace, depth, slots)
                result["values"]["cpu_seconds"] = cpu
                require(0 < result["values"]["peak_rss_bytes"] <= 2 << 30, "memory")
                row = dict(result, workload=workload, depth=depth, binding=e.digest(meta),
                           member=hashlib.sha256(raw).hexdigest(), preflight=pre, utc=time.time(),
                           stage=stage, pair=pair, side=side, engine=engine)
                db.execute("INSERT INTO native(data) VALUES(?)", (e.encode(row),))
                rows.append(row)
            result = language.summarize(rows, workload, depth)
            print(workload, depth, round(args.seconds-deadline+time.monotonic(), 1), "s",
                  *(result["scores"][metric]["outcome"] for metric in
                    ("requests_per_second", "A_p99_ns")), flush=True)
        require(len(language.project(db)["completed"]) == len(language.cells(args.study)), "incomplete")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("bench", "rust", "blood", "out"):
        parser.add_argument(key, type=Path)
    parser.add_argument("--study", choices=SEEDS, required=True)
    parser.add_argument("--seconds", type=int, required=True)
    with slot.exclusive():
        run(parser.parse_args())
