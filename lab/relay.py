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
                or redirect.netloc != team or not redirect.path.startswith("/cdn-cgi/access/login/")):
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
    for path in ("/", "/status.json"):
        access_check(review["host"], review["team"], path)


def destination(args, account):
    """Resolve the same request without sending it. Never inherit another account."""
    env = dict(os.environ, CLOUDFLARE_ACCOUNT_ID=account, CF_TELEMETRY_DISABLED="1")
    plan = subprocess.run([*args, "--dry-run"], check=True, env=env,
                          capture_output=True, timeout=10)
    target = edition.strict(plan.stdout)
    expected = (f"https://api.cloudflare.com/client/v4/accounts/{account}"
                f"/r2/buckets/{BUCKET}/objects/status.json")
    if not isinstance(target, dict) or target.get("method") != "PUT" or target.get("url") != expected:
        raise ValueError("unapproved upload destination")
    return env


def relay(status, cli, review=None):
    data = dashboard.read_status(status)
    now = time.time()
    if not 0 <= now-data["checked"] < 120:
        raise ValueError("stale collector")
    raw = edition.encode(data)
    if len(raw) > 4096:
        raise ValueError("size")
    args = [str(cli), "r2", "objects", "put", "status.json",
            "--bucket-name", BUCKET, "--content-type", "application/json"]
    if review is None:
        args.extend(["--local", "--persist-to", str(status.resolve().parent/"r2-local")])
    else:
        approval = edition.strict(review.read_bytes())
        guard(approval, now)
    with tempfile.TemporaryDirectory() as folder:
        payload = Path(folder)/"status.json"
        payload.write_bytes(raw)
        args.extend(["--file", str(payload)])
        env = None
        if review is not None:
            env = destination(args, approval["account"])
            now = time.time()
            cloud_budget.check(approval["budget"], now)
            if not 0 <= now-data["checked"] < 120 or edition.strict(review.read_bytes()) != approval:
                raise ValueError("sample expired or review changed")
        proc = subprocess.run(args, check=True, env=env, capture_output=True, timeout=25)
        receipt = edition.strict(proc.stdout)
        if (not isinstance(receipt, dict) or receipt.get("key") != "status.json"
                or receipt.get("size") != len(raw)):
            raise ValueError("invalid upload receipt")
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
