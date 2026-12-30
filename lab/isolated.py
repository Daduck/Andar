"""Run a fixed lab payload in a fresh, constrained local Linux container."""
import subprocess
import uuid

from . import evidence as e, pressure


def prepare(root):
    root.mkdir(exist_ok=False, parents=True)
    pressure.resources(root)
    meta = pressure.identify()
    info = {k: meta[k] for k in ("revision", "image", "platform", "kernel", "docker")}
    pressure.save(root/"build.json", info)
    return info


def execute(root, cap, seconds, program, payload, *, admission=None):
    pressure.resources(root)
    name = "andar-local-"+uuid.uuid4().hex
    size = f"{cap}m"
    guard = f"""
set -euo pipefail
export LC_ALL=C
test "$(id -u)" != 0
cg=/sys/fs/cgroup
test "$(cat $cg/memory.max)" = "{cap*1048576}"
test "$(cat $cg/memory.swap.max)" = 0
test "$(cat $cg/cpu.max)" = "200000 100000"
cd /var/lib/postgresql
"""
    cmd = ["docker", "run", "--pull=never", "--rm", "-i", "--name", name,
           "--network", "none", "--user", "postgres", "--memory", size, "--memory-swap", size,
           "--cpus", "2", "--entrypoint", "timeout", pressure.IMAGE,
           "-k", "5", str(seconds), "bash", "-c", guard+program]
    with (root/"stderr.log").open("xb") as err, (root/"output").open("xb") as out:
        try:
            if admission is not None:
                from . import activity
                activity.exchange(cmd, payload, out, err, seconds+30, admission)
            else:
                subprocess.run(cmd, input=payload, stdout=out, stderr=err, timeout=seconds+30, check=True)
        except subprocess.TimeoutExpired:
            subprocess.run(["docker", "stop", "-t", "2", name], timeout=15, stderr=err)
            raise
    e.require((root/"output").stat().st_size > 0, "empty result")
