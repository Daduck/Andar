"""One foreground build or measurement per local user, including WSL interop."""

from contextlib import contextmanager, ExitStack
import os
from pathlib import Path
import platform
import subprocess
import sys
import time

# Both Windows and WSL acquire the very same Windows kernel file lock.
# The pipe also releases it if the supervisor dies without running finally.
_WINDOWS = """
import msvcrt, os, sys
from pathlib import Path
with (Path(os.environ['LOCALAPPDATA']) / 'andar-worker.lock').open('a+b') as f:
    f.seek(0)
    try:
        msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    except PermissionError:
        sys.exit(73)
    print('ready', flush=True)
    sys.stdin.buffer.read(1)
"""


@contextmanager
def _acquire():
    if os.name == "nt" or "microsoft" in platform.release().lower():
        python = sys.executable if os.name == "nt" else "python.exe"
        with subprocess.Popen([python, "-I", "-c", _WINDOWS], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE) as lock:
            try:
                if lock.stdout.readline().strip() != b"ready":
                    if lock.wait() == 73:
                        raise BlockingIOError("local worker busy")
                    raise OSError("Windows interop unavailable")
                yield lock
            finally:
                lock.stdin.close()
    else:
        import fcntl
        with (Path.home() / ".andar-worker.lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield None


@contextmanager
def exclusive(deadline=None):
    # A leased E3 job may queue behind another local worker while its
    # heartbeats continue. Never wait beyond its original local cutoff.
    with ExitStack() as stack:
        while True:
            try:
                lock = stack.enter_context(_acquire())
                break
            except BlockingIOError:
                if deadline is None or time.monotonic() >= deadline:
                    raise
                time.sleep(.2)
        yield lock


if __name__ == "__main__":
    with exclusive():
        subprocess.run(["cargo", "build", "--locked", "--release", "-p", "andar-bench"],
                       check=True)
