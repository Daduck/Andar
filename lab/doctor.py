"""Check both the native high-water mark and an independent live child sample."""

import json
import subprocess
import sys

from . import agent, evidence as e, runner, slot


def probe():
    info = json.loads(subprocess.check_output([e.BENCH, "__resources"], timeout=30))
    c0, r0 = info["before"]
    c1, r1 = info["live"]
    c2, r2 = info["after"]
    e.require(None not in (c0, c1, c2, r0, r1, r2)
              and 0 <= c0 <= c1 <= c2 and c2 > c0 and 0 < r0
              and r0 + (24 << 20) <= r1 <= r2, "native counters")
    with subprocess.Popen([sys.executable, "-I", "-c",
                           "a=bytearray(32<<20);print('ready',flush=True);input()"],
                          stdin=subprocess.PIPE, stdout=subprocess.PIPE) as child:
        try:
            e.require(child.stdout.readline().strip() == b"ready")
            info["child_bytes"] = runner.peak_bytes(child)
            e.require(info["child_bytes"] >= 32 << 20, "child probe")
        finally:
            child.communicate(b"\n", timeout=10)
    info["ram_mib"] = agent.ram_mib()
    e.require(info["ram_mib"] > 0)
    return info


if __name__ == "__main__":
    with slot.exclusive():
        print(e.encode(probe()))
