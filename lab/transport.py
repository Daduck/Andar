"""One authenticated POST endpoint. No redirects, proxies, directory serving or shell."""

from contextlib import closing
import http.client
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
import os
import sqlite3
import ssl
import subprocess
import threading
import time

from . import evidence as e, fleet, history as h

LIMIT = 8 * h.MIB
PRIVATE = [ipaddress.ip_network(n) for n in ("127.0.0.0/8", "10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")]


def address(host):
    ip = ipaddress.IPv4Address(host)
    e.require(any(ip in net for net in PRIVATE), "expected loopback or private IPv4")
    return str(ip)


def save(path, data):
    tmp = path.with_suffix(".tmp")
    with tmp.open("w", encoding="utf-8") as out:
        os.chmod(tmp, 0o600)
        out.write(e.encode(data))
        out.flush()
        os.fsync(out.fileno())
    os.replace(tmp, path)


def provision(root, host):
    address(host)
    key = root / "server.key"
    e.require(not key.exists(), "existing credentials")
    # The system openssl on some Macs lacks req -addext.
    config = root / "request.cnf"
    config.write_text("[req]\ndistinguished_name=dn\n[dn]\n[server]\n"
                      f"subjectAltName=IP:{host}\n", encoding="ascii")
    subprocess.run(["openssl", "req", "-x509", "-newkey", "rsa:3072", "-nodes", "-days", "90",
                    "-subj", "/CN=AndarDB", "-config", config, "-extensions", "server",
                    "-keyout", key, "-out", root / "server.pem"],
                   stderr=subprocess.PIPE, timeout=60, check=True)
    os.chmod(key, 0o600)


def call(client, op, **fields):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.load_verify_locations(cadata=client["cert"])
    body = e.encode(dict(alias=client["alias"], token=client["token"], op=op, **fields)).encode()
    e.require(len(body) <= LIMIT, "oversize proof")
    with closing(http.client.HTTPSConnection(address(client["host"]), client["port"],
                                             context=ctx, timeout=15 if op == "submit" else 3)) as conn:
        conn.request("POST", "/v1/exchange", body, {"Content-Type": "application/json"})
        response = conn.getresponse()
        if response.status >= 500:
            raise OSError("coordinator unavailable")
        e.require(response.status == 200, "access or request denied")
        return json.loads(response.read(256 * 1024))


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):
        pass

    def do_POST(self):
        try:
            n = int(self.headers["Content-Length"])
            e.require(self.path == "/v1/exchange" and 0 < n <= LIMIT
                      and self.headers.get("Content-Type") == "application/json"
                      and not self.headers.get("Transfer-Encoding"))
            msg = json.loads(self.rfile.read(n))
            with closing(h.connect(self.server.root)) as db, h.transaction(db):
                before = time.perf_counter()
                reply = fleet.exchange(db, msg)
                if fleet.settings(db).get("scale"):
                    db.execute("INSERT INTO overhead VALUES(?,?,?)",
                               (time.time(), msg["op"], time.perf_counter()-before))
        except (ValueError, KeyError, TypeError, IndexError, OverflowError, RecursionError):
            return self.send_error(403)
        data = e.encode(reply).encode()
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


class PrivateServer(ThreadingHTTPServer):
    # Handshake timeouts in request threads keep stalled peers off the accept loop.
    def get_request(self):
        sock, addr = super().get_request()
        sock.settimeout(15)
        return self.ctx.wrap_socket(sock, server_side=True, do_handshake_on_connect=False), addr

    def handle_error(self, request, client_address):
        print("Private request failed", flush=True)


def serve(root, options):
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
    ctx.load_cert_chain(root / "server.pem", root / "server.key")
    with PrivateServer((address(options["host"]), options["port"]), Handler) as server:
        server.ctx, server.root = ctx, root
        if options.get("scale"):
            with closing(h.connect(root)) as db:
                db.execute("INSERT INTO starts VALUES(?)", (time.time(),))
        stop = threading.Event()

        def sweep():
            with closing(h.connect(root)) as db:
                while not stop.wait(1):
                    try:
                        with h.transaction(db):
                            fleet.expire(db, time.time())
                    except sqlite3.OperationalError as exc:
                        if not h.busy(exc):
                            raise

        thread = threading.Thread(target=sweep, daemon=True)
        thread.start()
        print("Private pool ready", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()
            thread.join()
