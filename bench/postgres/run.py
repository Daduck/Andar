"""Run one isolated SQL control. Requires a local Linux Docker daemon."""
import argparse
from pathlib import Path
import subprocess

IMAGE = "postgres@sha256:a3b48114862b375a73475637947e96ac529f8833eb805f85e9b3c7257e5f03e8"
HERE = Path(__file__).resolve().parent

parser = argparse.ArgumentParser()
parser.add_argument("out", type=Path)
parser.add_argument("--seconds", type=int, default=5, choices=range(1, 61))
args = parser.parse_args()
args.out.mkdir(parents=True, exist_ok=False)
script = "cd /tmp\n"
for name in ("fixture.sql", "lookup.sql", "scan.sql"):
    script += f"cat > {name} <<'END_SQL'\n{(HERE / name).read_text()}\nEND_SQL\n"
script += (HERE / "trial.sh").read_text()
with (args.out / "trial.log").open("xb") as log:
    log.write(f"{IMAGE}\n".encode())
    log.write(subprocess.check_output(["git", "rev-parse", "HEAD"], cwd=HERE))
    log.flush()
    subprocess.run(["docker", "run", "--rm", "-i", "--network", "none",
                    "--user", "postgres", "-e", f"SECONDS_PER_TRIAL={args.seconds}",
                    "--entrypoint", "bash", IMAGE, "-es"],
                   input=script.encode(), stdout=log, stderr=subprocess.STDOUT, check=True)
print("SQL checks passed. See trial.log.")
