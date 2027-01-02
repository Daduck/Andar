"""One-off private dashboard checks. Never upload an edition or follow a login."""
import argparse
import http.client
import json
from pathlib import Path

from . import dashboard, edition, preview, relay


def anonymous(site, host, team):
    routes = preview.routes(site)
    start = "/dashboard/" if "/dashboard/" in routes else "/"
    paths = [start, "/status.json", *sorted(routes.keys() - {start, "/"})]
    if start != "/":
        paths.append("/dashboard")
    for path in paths:
        try:
            relay.access_check(host, team, path)
        except (ValueError, OSError, http.client.HTTPException):
            raise ValueError(f"Access challenge missing or unverifiable at {path}") from None
    return len(paths)


def public_page(site, host):
    relay.check_host(host)
    routes = preview.routes(site)
    if "/dashboard/" not in routes:
        raise ValueError("split edition required")
    conn = http.client.HTTPSConnection(host, timeout=8)
    try:
        conn.request("GET", "/", headers={"Cache-Control": "no-store"})
        res = conn.getresponse()
        if (res.status != 200 or res.read(len(routes["/"])+1) != routes["/"]
                or res.getheader("Content-Security-Policy") != dashboard.public_policy(routes["/"])):
            raise ValueError("public edition unavailable or changed")
    finally:
        conn.close()


def inventory(site, status, local=False):
    sample = dashboard.read_status(status)
    raw = json.dumps(sample, allow_nan=False).encode() if local else edition.encode(sample)
    paths = {"/status.json":raw, **preview.routes(site)}
    return dict(checked=sample["checked"], paths={p:edition.route_type(p) for p in paths},
                expected={p:edition.digest(data) for p, data in paths.items()})


def archive_receipt(site):
    hashes = {path:edition.digest(data) for path, data in preview.routes(site).items()}
    dashboard.require("/dashboard/" in hashes and "/status.json" not in hashes)
    return (f"{len(hashes)} static files · status excluded · SHA-256 "
            + edition.digest(edition.encode(hashes)))


def receipt(site, status, local=False):
    spec = inventory(site, status, local)
    return (f"{len(spec['paths'])} files · sample {spec['checked']} · SHA-256 "
            + edition.digest(edition.encode(spec["expected"])))


def reader(site, status, host=None, port=None):
    if host is not None and port is None:
        relay.check_host(host)
        origin = "https://" + host
    elif host is None and type(port) is int and 0 < port <= 65535:
        origin = f"http://127.0.0.1:{port}"
    else:
        raise ValueError("choose a single reader origin")
    spec = dict(origin=origin, **inventory(site, status, local=host is None))
    template = Path(__file__).with_name("reader-check.js").read_text(encoding="utf-8")
    return (template.replace("/* review */ null", edition.encode(spec).decode())
            .replace("/* collect */ null", edition.asset("receipt.js").decode().strip()))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("site", type=Path)
    modes = cli.add_subparsers(dest="mode", required=True)
    public = modes.add_parser("anonymous", help="Require a challenge on every path")
    public.add_argument("host")
    public.add_argument("team")
    public.add_argument("--public", action="store_true", help="Also verify the signed-out landing page")
    modes.add_parser("archive", help="Compute the split archive receipt without live status")
    offline = modes.add_parser("receipt", help="Compute the expected browser receipt offline")
    offline.add_argument("status", type=Path)
    offline.add_argument("--preview", action="store_true", help="Use local preview status encoding")
    private = modes.add_parser("reader", help="Write a private Playwright check offline")
    private.add_argument("status", type=Path)
    private.add_argument("output", type=Path)
    target = private.add_mutually_exclusive_group(required=True)
    target.add_argument("--host")
    target.add_argument("--port", type=int, help="Loopback preview only")
    args = cli.parse_args()
    if args.mode == "anonymous":
        print("Anonymous challenges:", anonymous(args.site, args.host, args.team))
        if args.public:
            public_page(args.site, args.host)
            print("Public page verified")
    elif args.mode == "archive":
        print(archive_receipt(args.site))
    elif args.mode == "receipt":
        print(receipt(args.site, args.status, args.preview))
    else:
        code = reader(args.site, args.status, args.host, args.port)
        with args.output.open("x", encoding="utf-8") as out:
            out.write(code)
