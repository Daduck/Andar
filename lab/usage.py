"""Refresh the dashboard's account-wide R2 forecast using read-only API calls."""
import argparse
from datetime import datetime, timezone
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import time
import urllib.request

from . import cloud_budget, edition, relay, telemetry

QUERY = """{viewer{accounts(filter:{accountTag:"ACCOUNT"}){
  recent:r2OperationsAdaptiveGroups(limit:1,filter:{datetime_geq:"RECENT"}){sum{requests}}
  month:r2OperationsAdaptiveGroups(limit:1,filter:{datetime_geq:"MONTH"}){sum{requests}}
  sizes:r2StorageAdaptiveGroups(limit:500,filter:{datetime_geq:"MONTH"}){dimensions{bucketName} max{payloadSize metadataSize}}
}}}"""


def forecast(data, buckets, now, tabs):
    def nonnegative(value):
        if type(value) is not int or value < 0:
            raise ValueError("invalid usage")
        return value

    def requests(period):
        row, = data[period]
        return nonnegative(row["sum"]["requests"])

    sizes = data["sizes"]
    names = {row["dimensions"]["bucketName"] for row in sizes}
    if (len(sizes) >= 500 or len(names) != len(sizes) or not buckets <= names
            or relay.BUCKET not in buckets):
        raise ValueError("incomplete storage coverage")
    # Include historical buckets and peak metadata. Treat every operation as
    # chargeable in both classes, including this project's existing traffic.
    peak = sum(nonnegative(row["max"][key]) for row in sizes
               for key in ("payloadSize", "metadataSize"))
    operations = 2 * max(requests("month"), 31 * requests("recent"))
    other = dict(storage=max(4_000_000_000, 2 * peak),
                 writes=max(100_000, operations), reads=max(1_000_000, operations))
    budget = dict(checked=now, until=now+cloud_budget.MAX_AGE, other=other,
                  tabs=tabs, standard=True, static_only=True)
    cloud_budget.check(budget, now)
    return budget


class Direct(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None


def refresh(review, cli):
    account = review["account"]
    if not re.fullmatch("[a-f0-9]{32}", account):
        raise ValueError("account")
    now = int(time.time())
    proc = subprocess.run([cli, "auth", "token", "--json"], check=True,
                          capture_output=True, timeout=30,
                          env=dict(os.environ, WRANGLER_SEND_METRICS="false"))
    token = json.loads(proc.stdout)["token"]
    opener = urllib.request.build_opener(Direct())

    def request(path, body=None):
        req = urllib.request.Request("https://api.cloudflare.com/client/v4/"+path,
                                     headers={"Authorization":"Bearer "+token,
                                              "Content-Type":"application/json"},
                                     data=body)
        with opener.open(req, timeout=15) as result:
            obj = edition.strict(result.read())
        if obj.get("errors") or (body is None and obj.get("success") is not True):
            raise ValueError("Cloudflare usage unavailable")
        return obj

    prefix = "accounts/"+account+"/"
    base = prefix+"r2/buckets"
    listing = request(base)
    buckets = {item["name"] for item in listing["result"]["buckets"]}
    if len(buckets) != listing["result_info"]["total_count"]:
        raise ValueError("incomplete bucket list")
    bucket = base+"/"+relay.BUCKET
    if request(bucket)["result"]["storage_class"] != "Standard":
        raise ValueError("storage class")
    if request(bucket+"/domains/managed")["result"]["enabled"] is not False:
        raise ValueError("public bucket endpoint")
    domain, = request(bucket+"/domains/custom")["result"]["domains"]
    if (domain["domain"] != review["host"] or domain["enabled"] is not True
            or domain["status"] != dict(ssl="active", ownership="active")):
        raise ValueError("unexpected bucket domain")
    worker = prefix+"workers/scripts/andar-research/"
    aliases = request(worker+"subdomain")["result"]
    if aliases["enabled"] is not False or aliases["previews_enabled"] is not False:
        raise ValueError("unexpected Worker endpoint")
    current, = request(worker+"deployments")["result"]["deployments"][0]["versions"]
    if current["percentage"] != 100 or not re.fullmatch("[a-f0-9-]{36}", current["version_id"]):
        raise ValueError("unexpected deployment")
    resources = request(worker+"versions/"+current["version_id"])["result"]["resources"]
    if resources["bindings"] or resources["script"]["handlers"]:
        raise ValueError("expected static assets only")

    def stamp(days):
        return datetime.fromtimestamp(now-days*86400, timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")

    query = QUERY.replace("ACCOUNT", account).replace("MONTH", stamp(31)).replace("RECENT", stamp(1))
    row, = request("graphql", edition.encode(dict(query=query)))["data"]["viewer"]["accounts"]
    budget = forecast(row, buckets, now, review["budget"]["tabs"])
    updated = dict(review, budget=budget)
    relay.guard(updated, time.time())
    return updated


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("review", type=Path)
    cli.add_argument("output", type=Path)
    cli.add_argument("--wrangler", default=shutil.which("wrangler"))
    args = cli.parse_args()
    if args.output.resolve() == args.review.resolve():
        cli.error("keep the approved review separate")
    result = refresh(edition.strict(args.review.read_bytes()), args.wrangler)
    telemetry.write(args.output, result)
    print("Forecast accepted until", result["budget"]["until"])
