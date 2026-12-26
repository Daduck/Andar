"""One foreground build or measurement per local user, including WSL interop."""

from contextlib import contextmanager
import os
from pathlib import Path
import platform
import subprocess
import sys

# Both Windows and WSL acquire the very same Windows kernel file lock.
# The pipe also releases it if the supervisor dies without running finally.
_WINDOWS = """
import msvcrt, os, sys
from pathlib import Path
with (Path(os.environ['LOCALAPPDATA']) / 'andar-worker.lock').open('a+b') as f:
    f.seek(0)
    msvcrt.locking(f.fileno(), msvcrt.LK_NBLCK, 1)
    print('ready', flush=True)
    sys.stdin.buffer.read(1)
"""


@contextmanager
def exclusive():
    if os.name == "nt" or "microsoft" in platform.release().lower():
        python = sys.executable if os.name == "nt" else "python.exe"
        with subprocess.Popen([python, "-I", "-c", _WINDOWS], stdin=subprocess.PIPE,
                              stdout=subprocess.PIPE) as lock:
            try:
                if lock.stdout.readline().strip() != b"ready":
                    raise OSError("Windows worker busy or interop unavailable")
                yield lock
            finally:
                lock.stdin.close()
    else:
        import fcntl
        with (Path.home() / ".andar-worker.lock").open("a+b") as lock:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            yield None


if __name__ == "__main__":
    with exclusive():
        subprocess.run(["cargo", "build", "--locked", "--release", "-p", "andar-bench"],
                       check=True)
