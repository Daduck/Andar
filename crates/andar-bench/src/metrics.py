"""Sample the benchmark process from outside its timed region."""
import json
import os
import sys
from pathlib import Path

pid = int(sys.argv[1])
cpu = peak = None
if sys.platform.startswith("linux"):
    proc = Path("/proc") / str(pid)
    fields = (proc / "stat").read_text().rsplit(")", 1)[1].split()
    cpu = sum(map(int, fields[11:13])) / os.sysconf("SC_CLK_TCK")
    for line in (proc / "status").read_text().splitlines():
        if line.startswith("VmHWM:"):
            peak = int(line.split()[1]) * 1024
elif sys.platform == "win32":
    import ctypes as c
    kernel = c.windll.kernel32
    kernel.OpenProcess.restype = c.c_void_p
    handle = c.c_void_p(kernel.OpenProcess(0x0410, False, pid))
    times = [c.c_ulonglong() for _ in range(4)]
    if kernel.GetProcessTimes(handle, *(c.byref(t) for t in times)):
        cpu = (times[2].value + times[3].value) / 10_000_000
    class Counters(c.Structure):
        _fields_ = [("size", c.c_uint32), ("faults", c.c_uint32),
                    ("peak", c.c_size_t), ("rest", c.c_size_t * 7)]
    mem = Counters()
    if c.windll.psapi.GetProcessMemoryInfo(handle, c.byref(mem), c.sizeof(mem)):
        peak = mem.peak
    kernel.CloseHandle(handle)
print(json.dumps([cpu, peak]))
