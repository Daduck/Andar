"""Read-only study index. Only serve reviewed, hash-pinned projections."""
import argparse
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
from pathlib import Path
import socket
import threading
import time

WEB = Path(__file__).with_name("web")
STUDIES = {"5b": "panels", "5a": "pressure", "4g": "native", "e7": "pools", "e6": "pools",
           "5c": "cells", "7a": "cells", "7b": "cells"}
ASSETS = {"/"+name: name for name in (
    "app.js", "style.css", "mark.svg", "pressure.js", "overview.js", "search.js",
    "sustained.js", "reuse.js", "dashboard.css", "dashboard.js")}
MIME = {".css": "text/css", ".js": "text/javascript", ".html": "text/html", ".svg": "image/svg+xml"}


def read_studies(root):
    # The pins are the operator's separate approval of these exact bytes.
    pins = json.loads((root/"pins.json").read_bytes())
    if not pins or not pins.keys() <= STUDIES.keys():
        raise ValueError("unrecognized studies")
    result = {}
    for key, digest in pins.items():
        raw = (root/(key+".json")).read_bytes()
        if hashlib.sha256(raw).hexdigest() != digest:
            raise ValueError("unreviewed export")
        data = json.loads(raw)
        fields = {"version", STUDIES[key]}
        if key == "5b":
            fields.update(("state", "recorded", "planned", "latest", "next", "digest"))
        elif key == "7b":
            fields.add("observer")
        elif STUDIES[key] != "cells":
            fields.update(("campaigns", "searches"))
        if (data.get("version") != 1 or not data.get(STUDIES[key]) or data.keys()-fields
                or data.get("campaigns") or data.get("searches")):
            raise ValueError("unexpected projection")
        result["/"+key+"/progress.json"] = raw
    return result


def private_lan(value):
    interface = ipaddress.IPv4Interface(value)
    network = interface.network
    if (network.prefixlen != 24 or interface.ip in (network.network_address, network.broadcast_address)
            or not any(network.subnet_of(ipaddress.IPv4Network(cidr))
                       for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))):
        raise ValueError("use a private IPv4 host address with /24")
    return interface


def status(studies, sample):
    at, west, south = sample
    fresh = 0 <= time.time()-at < 180
    peers = [v if fresh and type(v) is bool else None for v in (west, south)]
    return json.dumps(dict(studies=[path.split("/")[1] for path in studies],
                           checked=at if fresh else None, peers=peers)).encode()


class Reader(BaseHTTPRequestHandler):
    def do_GET(self):
        srv = self.server
        host = srv.server_address[0]
        names = [host] if srv.lan else [host, "localhost"]
        if (self.headers.get_all("Host") not in [[f"{h}:{srv.server_port}"] for h in names]
                or srv.lan and ipaddress.ip_address(self.client_address[0]) not in srv.lan.network):
            return self.send_error(403)
        mime = "application/json"
        if self.path == "/status.json":
            data = status(srv.studies, srv.sample())
        elif self.path in srv.studies:
            data = srv.studies[self.path]
        else:
            asset = ASSETS.get(self.path)
            if self.path == "/":
                asset = "home.html"
            elif self.path.endswith("/") and self.path+"progress.json" in srv.studies:
                asset = "home.html" if STUDIES[self.path.strip("/")] in {"panels", "cells"} else "index.html"
            if not asset:
                return self.send_error(404)
            data = (WEB/asset).read_bytes()
            mime = MIME[Path(asset).suffix]
        self.send_response(200)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Fresh", "1")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy", "default-src 'self'; object-src 'none'; "
                         "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


class DashboardServer(ThreadingHTTPServer):
    # Windows otherwise allows two HTTP servers to receive the same address.
    allow_reuse_address = not hasattr(socket, "SO_EXCLUSIVEADDRUSE")

    def server_bind(self):
        if hasattr(socket, "SO_EXCLUSIVEADDRUSE"):
            self.socket.setsockopt(socket.SOL_SOCKET, socket.SO_EXCLUSIVEADDRUSE, 1)
        super().server_bind()


def listener(studies, port, lan=None, sample=lambda: (0, None, None)):
    server = DashboardServer((str(lan.ip) if lan else "127.0.0.1", port), Reader)
    server.lan, server.studies, server.sample = lan, studies, sample
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--port", type=int, default=8789)
    parser.add_argument("--lan", type=private_lan)
    args = parser.parse_args()
    studies = read_studies(args.root)
    with listener(studies, args.port) as local:
        if args.lan:
            remote = listener(studies, args.port, args.lan)
            threading.Thread(target=remote.serve_forever, daemon=True).start()
        print(f"http://127.0.0.1:{local.server_port}/", flush=True)
        local.serve_forever()
