"""An outbound status writer. Uses cf's local R2 simulator unless explicitly activated."""
import argparse
import http.client
import os
from pathlib import Path
import re
import subprocess
import tempfile
import time
from urllib.parse import urlsplit

from . import cloud_budget, dashboard, edition

BUCKET = "andar-research-status"


def check_host(host):
    if not re.fullmatch(r"[a-z0-9-]+(?:\.[a-z0-9-]+){2,}", host):
        raise ValueError("invalid Access host")


def access_check(host, team, path):
    check_host(host)
    if not re.fullmatch(r"[a-z0-9-]+\.cloudflareaccess\.com", team):
        raise ValueError("invalid Access team")
    conn = http.client.HTTPSConnection(host, timeout=8)
    try:
        conn.request("GET", path, headers={"Cache-Control": "no-store"})
        res = conn.getresponse()
        redirect = urlsplit(res.getheader("Location", ""))
        if (res.status not in (302, 303, 307) or redirect.scheme != "https"
                or redirect.netloc != team or redirect.path != "/cdn-cgi/access/login/"+host):
            raise ValueError("Access challenge missing")
    finally:
        conn.close()


def guard(review, now):
    if set(review) != {"account", "budget", "host", "team", "access", "no_cache", "private_routes"}:
        raise ValueError("cloud review missing")
    cloud_budget.check(review["budget"], now)
    if (not all(review[k] is True for k in ("access", "no_cache", "private_routes"))
            or not re.fullmatch(r"[a-f0-9]{32}", review["account"])):
        raise ValueError("access review missing")
    for path in ("/dashboard/", "/status.json"):
        access_check(review["host"], review["team"], path)


def upload(account, payload, raw):
    """Use only the bucket-scoped S3 interface. No profile, proxy or redirects."""
    key = os.environ.get("ANDAR_R2_KEY_ID", "")
    secret = os.environ.get("ANDAR_R2_SECRET", "")
    if (not re.fullmatch(r"[a-f0-9]{32}", account)
            or not re.fullmatch(r"[a-f0-9]{32}", key)
            or not re.fullmatch(r"[a-f0-9]{64}", secret)):
        raise ValueError("invalid account or missing R2 credentials")
    url = f"https://{account}.r2.cloudflarestorage.com/{BUCKET}/status.json"
    # Use the system curl. Never put credentials on argv, in a file or in the child env.
    env = {k: os.environ[k] for k in ("SystemRoot", "WINDIR") if k in os.environ}
    curl = Path(env["SystemRoot"])/"System32"/"curl.exe" if os.name == "nt" else Path("/usr/bin/curl")
    args = [str(curl), "--disable", "--silent", "--fail", "--proto", "=https",
            "--noproxy", "*", "--max-time", "20", "--aws-sigv4", "aws:amz:auto:s3",
            "--config", "-", "--header", "Content-Type: application/json",
            "--header", "Cache-Control: private, no-store",
            "--header", "x-amz-content-sha256: "+edition.digest(raw),
            "--upload-file", str(payload), "--output", os.devnull,
            "--write-out", "%{http_code}\n%{url_effective}\n%{size_upload}\n%header{etag}", url]
    proc = subprocess.run(args, input=f'user = "{key}:{secret}"\n'.encode(), env=env,
                          check=True, capture_output=True, timeout=25)
    receipt = proc.stdout.decode("ascii").splitlines()
    if (len(receipt) != 4 or receipt[:3] != ["200", url, str(len(raw))]
            or not re.fullmatch(r'"[a-f0-9]{32}"', receipt[3])):
        raise ValueError("invalid R2 upload receipt")


def relay(status, cli, review=None):
    data = dashboard.read_status(status)
    now = time.time()
    if not 0 <= now-data["checked"] < 120:
        raise ValueError("stale collector")
    raw = edition.encode(data)
    if len(raw) > 4096:
        raise ValueError("size")
    if review is not None:
        approval = edition.strict(review.read_bytes())
        guard(approval, now)
    with tempfile.TemporaryDirectory() as folder:
        payload = Path(folder)/"status.json"
        payload.write_bytes(raw)
        if review is not None:
            now = time.time()
            cloud_budget.check(approval["budget"], now)
            if not 0 <= now-data["checked"] < 120 or edition.strict(review.read_bytes()) != approval:
                raise ValueError("sample expired or review changed")
            upload(approval["account"], payload, raw)
        else:
            args = [str(cli), "r2", "objects", "put", "status.json",
                    "--bucket-name", BUCKET, "--content-type", "application/json",
                    "--local", "--persist-to", str(status.resolve().parent/"r2-local"),
                    "--file", str(payload)]
            env = {k:v for k, v in os.environ.items() if not k.startswith("ANDAR_R2_")}
            proc = subprocess.run(args, check=True, env=env, capture_output=True, timeout=25)
            receipt = edition.strict(proc.stdout)
            if (not isinstance(receipt, dict) or receipt.get("key") != "status.json"
                    or receipt.get("size") != len(raw)):
                raise ValueError("invalid local upload receipt")
    return data["checked"]


def run(status, cli, review, once):
    failures = 0
    sent = 0
    while True:
        started = time.monotonic()
        try:
            if dashboard.read_status(status)["checked"] > sent:
                sent = relay(status, cli, review)
                print("Published sample", sent, flush=True)
            failures = 0
        except (ValueError, KeyError, TypeError, OSError, subprocess.SubprocessError) as err:
            if once:
                raise
            print("Status withheld", type(err).__name__, flush=True)
            failures = min(failures+1, 4)
        if once:
            return
        time.sleep(max(1, 60*2**failures-(time.monotonic()-started)))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("status", type=Path)
    cli.add_argument("--cf", type=Path, default=Path("cf"))
    cli.add_argument("--live-review", type=Path, help="Activate writes after all gates pass")
    cli.add_argument("--once", action="store_true")
    args = cli.parse_args()
    run(args.status, args.cf, args.live_review, args.once)
