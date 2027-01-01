"""Run one private buffered segment sweep and independently recount its read boundaries."""
import argparse
import ctypes
import os
from pathlib import Path
import subprocess

from . import evidence as e, frozen, pressure, slot

BINARY = frozen.BINARY.with_name("segments"+frozen.BINARY.suffix)
SIZES = (0, 32, 128, 512, 2048, 8192)
HALF = 4112


def recount(capacity, width):
    starts = [0, HALF-width, 31, 127, 511, 2047, 4079]
    calls = whole = 0
    count = 512 if width == 1 else 256
    for i in range(count//2):
        block = starts[i] if i < len(starts) else (7919*i+42) % (HALF-width+1)
        for start in (block, block+HALF):
            if capacity:
                objects = {j//capacity for j in range(start, start+width)}
                calls += len(objects)
                whole += sum(min(capacity, 2*HALF-j*capacity) for j in objects)*8192
            else:
                calls += width
    return dict(count=count, requests=calls, useful=count*width*8192,
                requested=count*width*(8192 if capacity else 8200), whole=whole or None)


def capture(command, timeout):
    if os.name != "nt":
        import resource

        def cpu():
            stats = resource.getrusage(resource.RUSAGE_CHILDREN)
            return stats.ru_utime+stats.ru_stime
        before = cpu()
    with subprocess.Popen(command, stdout=subprocess.PIPE) as process:
        try:
            raw, _ = process.communicate(timeout=timeout)
        except subprocess.TimeoutExpired:
            process.kill()
            raise
        e.require(process.returncode == 0, "segment read")
        if os.name == "nt":
            ticks = [ctypes.c_ulonglong() for _ in range(4)]
            ok = ctypes.windll.kernel32.GetProcessTimes(ctypes.c_void_p(int(process._handle)),
                                                       *(ctypes.byref(t) for t in ticks))
            e.require(ok, "process CPU unavailable")
            seconds = (ticks[2].value+ticks[3].value)/10**7
        else:
            seconds = cpu()-before
    return raw, seconds


def measure(path, size):
    raw, seconds = capture([BINARY, path, str(size)], 300)
    stored = sum(p.stat().st_size for p in path.rglob("*") if p.is_file())
    metadata = stored-2*HALF*8192
    e.require(metadata == (88+28*2*HALF if size else 32+8*2*HALF), "unexpected retained bytes")
    result = dict(capacity=size, metadata=metadata, cpu_seconds=seconds)
    for width, line in zip((1, 16), raw.decode("ascii").splitlines(), strict=True):
        tag, *fields = line.split()
        length, count, calls, cold, median, p99 = map(int, fields)
        row = recount(size, width)
        e.require(tag == "reads" and length == width and count == row["count"] and
                  calls == row["requests"] and cold == (row["whole"] or row["requested"])
                  and 0 <= median <= p99, "read accounting")
        result[str(width)] = dict(row, median_ns=median, p99_ns=p99)
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    root = cli.parse_args().root
    with slot.exclusive():
        root.mkdir(parents=True)
        pressure.resources(root)
        for size in SIZES:
            row = measure(root/str(size), size)
            pressure.save(root/f"{size}.json", row)
            print(e.encode(row), flush=True)
