"""One Windows x64 build per toolchain. Use fresh output and database paths."""
import ctypes as c
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from lab import slot


def cost(command, cwd):
    # Assign the launcher before it can create any compiler or linker.
    kernel = c.WinDLL("kernel32", use_last_error=True)
    kernel.CreateJobObjectW.restype = c.c_void_p
    job = c.c_void_p(kernel.CreateJobObjectW(None, None))
    if not job.value:
        raise c.WinError(c.get_last_error())
    script = ("import sys,subprocess; sys.stdin.buffer.read(1)==b'1' or sys.exit(2);"
              "sys.exit(subprocess.call(sys.argv[1:]))")
    try:
        with subprocess.Popen([sys.executable, "-I", "-c", script, *command],
                              cwd=cwd, stdin=subprocess.PIPE) as p:
            if not kernel.AssignProcessToJobObject(job, c.c_void_p(int(p._handle))):
                p.stdin.close()
                raise c.WinError(c.get_last_error())
            start = time.monotonic()
            p.communicate(b"1")
            wall = time.monotonic()-start
            if p.returncode:
                raise subprocess.CalledProcessError(p.returncode, command)
        # JOBOBJECT_EXTENDED_LIMIT_INFORMATION (class 9) ends in two SIZE_Ts.
        limits = (c.c_uint64 * 18)()
        accounting = (c.c_int64 * 6)()
        for kind, buf in ((9, limits), (1, accounting)):
            if not kernel.QueryInformationJobObject(job, kind, c.byref(buf), c.sizeof(buf), None):
                raise c.WinError(c.get_last_error())
        return dict(tool=command[0], seconds=wall, cpu_seconds=sum(accounting[:2])/1e7,
                    peak_process_commit=limits[-2], peak_job_commit=limits[-1])
    finally:
        kernel.CloseHandle(job)


if __name__ == "__main__":
    if sys.platform != "win32" or c.sizeof(c.c_void_p) != 8:
        sys.exit("Windows x64 only")
    base = Path(sys.argv[1]).resolve()
    src = Path(__file__).resolve().parent
    with slot.exclusive():
        base.mkdir()
        shutil.copytree(src/"src", base/"src")
        shutil.copy(src/"package.blood", base)
        os.environ["CARGO_NET_OFFLINE"] = "true"
        os.environ["CARGO_TARGET_DIR"] = str(base/"target")
        with (base/"cost.jsonl").open("x", encoding="utf-8") as log:
            for cmd, cwd in [
                (["cargo", "build", "--locked", "--release", "-p", "andar-bench"], src.parents[1]),
                (["blood", "build", "--db", "./store", "--release", "--opt", "3",
                  "--lto", "off", "-o", "./blood-cache.exe"], base),
            ]:
                result = json.dumps(cost(cmd, cwd))
                print(result, file=log, flush=True)
                print(result, flush=True)
