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


def reader(site, status, host=None, port=None):
    if host is not None and port is None:
        relay.check_host(host)
        origin = "https://" + host
    elif host is None and type(port) is int and 0 < port <= 65535:
        origin = f"http://127.0.0.1:{port}"
    else:
        raise ValueError("choose a single reader origin")
    sample = dashboard.read_status(status)
    # The preview serializes the same validated sample differently from the relay.
    raw = edition.encode(sample) if host else json.dumps(sample, allow_nan=False).encode()
    expected = {}
    for path, data in {"/status.json": raw, **preview.routes(site)}.items():
        suffix = ".html" if path.endswith("/") else Path(path).suffix
        expected[path] = [edition.digest(data), dashboard.MIME.get(suffix, "application/json")]
    spec = dict(origin=origin, checked=sample["checked"], expected=expected)
    template = Path(__file__).with_name("reader-check.js").read_text(encoding="utf-8")
    return template.replace("/* review */ null", edition.encode(spec).decode())


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("site", type=Path)
    modes = cli.add_subparsers(dest="mode", required=True)
    public = modes.add_parser("anonymous", help="Require a challenge on every path")
    public.add_argument("host")
    public.add_argument("team")
    public.add_argument("--public", action="store_true", help="Also verify the signed-out landing page")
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
    else:
        code = reader(args.site, args.status, args.host, args.port)
        with args.output.open("x", encoding="utf-8") as out:
            out.write(code)
