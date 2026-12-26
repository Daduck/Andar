"""Bind each measurement to a previously recorded request. Trust only local builds."""

import csv
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import subprocess

ROOT = Path(__file__).resolve().parents[1]
BENCH = ROOT / "target/release" / ("andar-bench.exe" if os.name == "nt" else "andar-bench")
CASES = ("alone", "mixed", "shift", "uniform", "scan")
CANDIDATES = ("clock", "scan-resistant")


class Invalid(ValueError):
    """Only these fixed reason codes may leave the private evaluator."""


def require(condition, reason="schema"):
    if not condition:
        raise Invalid(reason)


def encode(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), allow_nan=False)


def digest(value):
    return hashlib.sha256(encode(value).encode()).hexdigest()


def file_hash(paths):
    result = hashlib.sha256()
    for path in paths:
        with path.open("rb") as stream:
            for chunk in iter(lambda: stream.read(1024 * 1024), b""):
                result.update(chunk)
    return result.hexdigest()


def identity():
    def git(*args):
        return subprocess.check_output(["git", *args], cwd=ROOT, timeout=10).strip()

    build = json.loads(subprocess.check_output([BENCH, "identity"], timeout=10))
    require(build["commit"] == git("rev-parse", "HEAD").decode()
            and build["dirty"] is False and not git("status", "--porcelain")
            and build["profile"] == "release"
            and build["binary_sha256"] == file_hash([BENCH])
            and build["lock"].encode() == (ROOT / "Cargo.lock").read_bytes(),
            "build")
    evaluator = digest({p.name: p.read_text(encoding="utf-8") for p in (ROOT / "lab").glob("*.py")})
    return dict(build=build, evaluator=evaluator,
                host=digest([platform.node(), platform.platform(), os.cpu_count()]))


def input_hash(profile, seed, layer):
    data = subprocess.check_output([BENCH, "__inputs", profile, str(seed), layer], timeout=30)
    return hashlib.sha256(data).hexdigest()


def check_run(folder, request, build):
    manifest = json.loads((folder / "run.json").read_bytes())
    env = manifest["environment"]
    require(env["job"] == digest(request) and all(env[k] == v for k, v in build.items()),
            "identity")
    spec = manifest.get("input", manifest)
    require(spec["profile"] == request["profile"] and spec["seed"] == request["seed"],
            "workload")
    cases = CASES if request["layer"] == "simulation" else ("mixed",)
    paths = [folder / f"{case}.{ext}" for case in cases for ext in ("trace", "oracle")]
    require(file_hash(paths) == request["inputs"], "workload")


def improvement(reference, candidate, higher=False):
    if reference is None or candidate is None:
        return None
    require(all(type(v) in (float, int) and math.isfinite(v) and v >= 0
                for v in (reference, candidate)), "metric")
    if reference == 0:
        return None
    return (100 if higher else -100) * (candidate - reference) / reference


def simulation(folder, request, build, execute):
    """One generator invocation per seed, two comparisons from the verified replay."""
    require(request["layer"] == "simulation" and request["reference"] == "lru", "reference")
    execute(["demo", "--profile", request["profile"], "--seed", str(request["seed"]),
             "--out", folder])
    check_run(folder, request, build)
    # compare reconstructs the summary in memory after a full deterministic replay.
    verified = execute(["compare", "--run", folder], verify=True)
    rows = list(csv.DictReader(verified.decode("utf-8").splitlines()))
    counts = {(r["case"], r["policy"]): int(r["source_bytes"]) for r in rows}
    expected = {(c, p) for c in CASES for p in ("lru", *CANDIDATES)}
    require(set(counts) == expected and len(rows) == len(expected), "incomplete")
    # Ignore the standalone report's per-case winner and signed byte column.
    return [dict(workload=case, candidate=name, metric="source_bytes",
                 reference=counts[case, "lru"], value=counts[case, name])
            for case in CASES for name in CANDIDATES]
