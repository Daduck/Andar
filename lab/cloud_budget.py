"""Bound E8 traffic against a private account-wide R2 Standard forecast."""
import argparse
import json
import math
from pathlib import Path
import time

MONTH = 31 * 86400
LIMITS = dict(storage=10_000_000_000, writes=1_000_000, reads=10_000_000)
PER_HOST = 1024
MAX_AGE = 86400


def estimate(machines=3, tabs=1):
    if not (1 <= machines <= 100 and 1 <= tabs <= 100):
        raise ValueError("outside modeled range")
    # One combined PUT per minute, one GET per visible tab every 30 s.
    return dict(storage=1024+PER_HOST*machines, writes=MONTH//60, reads=tabs*MONTH//30)


def check(record, now=None):
    """Require a fresh, reviewed forecast including all other workloads."""
    now = time.time() if now is None else now
    if set(record) != {"checked", "until", "other", "tabs", "standard", "static_only"}:
        raise ValueError("budget fields")
    if (not all(type(record[k]) is int for k in ("checked", "until", "tabs")) or
            not record["checked"] <= now < record["until"] <= record["checked"]+MAX_AGE or
            record["standard"] is not True or record["static_only"] is not True):
        raise ValueError("expired or ineligible budget")
    usage = record["other"]
    if set(usage) != set(LIMITS):
        raise ValueError("missing account totals")
    planned = estimate(tabs=record["tabs"])
    for key, limit in LIMITS.items():
        value = usage[key]
        if (type(value) not in (int, float) or not math.isfinite(value) or value < 0
                or value + 2*planned[key] > limit*0.8):
            raise ValueError("insufficient " + key + " margin")
    return planned


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--review", type=Path)
    args = cli.parse_args()
    if args.review:
        print(check(json.loads(args.review.read_bytes())))
    else:
        for size in (3, 10, 100):
            print(size, estimate(size), "unbatched writes", size*MONTH//60)
