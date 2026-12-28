"""Loopback reader with a fixed route table. No directory serving or worker commands."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
import threading

from . import evidence, public

ASSETS = Path(__file__).with_name("web")
ROUTES = {"/sustained.js": ("sustained.js", "text/javascript"),
          "/pressure.js": ("pressure.js", "text/javascript"),
          "/reuse.js": ("reuse.js", "text/javascript"),
          "/search.js": ("search.js", "text/javascript"),
          "/overview.js": ("overview.js", "text/javascript"),
          "/mark.svg": ("mark.svg", "image/svg+xml"),
          "/": ("index.html", "text/html"), "/style.css": ("style.css", "text/css"),
          "/app.js": ("app.js", "text/javascript")}


class Handler(BaseHTTPRequestHandler):
    def do_GET(self):
        if self.headers.get("Host") not in {f"{host}:{self.server.server_port}"
                                           for host in ("127.0.0.1", "localhost")}:
            return self.send_error(403)
        if self.path == "/progress.json":
            data, fresh = self.server.snapshot
            if data is None:
                return self.send_error(503)
            mime = "application/json"
        elif self.path in ROUTES:
            file, mime = ROUTES[self.path]
            data, fresh = (ASSETS / file).read_bytes(), True
        else:
            return self.send_error(404)
        self.send_response(200)
        self.send_header("Content-Type", mime + "; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Content-Type-Options", "nosniff")
        self.send_header("Content-Security-Policy",
                         "default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'")
        self.send_header("X-Fresh", "1" if fresh else "0")
        self.end_headers()
        self.wfile.write(data)

    def log_message(self, *args):
        pass


def serve(root, includes, port, *, project=public.snapshot):
    with ThreadingHTTPServer(("127.0.0.1", port), Handler) as server:
        server.snapshot = None, False
        stop = threading.Event()

        def refresh():
            cache = {}
            while not stop.is_set():
                try:
                    # Avoid writing heartbeat-only changes to disk. Explicit
                    # offline exports still rebuild and persist the projection.
                    payload = project([root, *includes], cache)
                    server.snapshot = evidence.encode(payload).encode(), True
                except Exception as exc:
                    # An invalid record or full disk must never expose an incomplete export.
                    server.snapshot = server.snapshot[0], False
                    print("Export failed", type(exc).__name__, flush=True)
                stop.wait(5)

        thread = threading.Thread(target=refresh, daemon=True)
        thread.start()
        print(f"http://127.0.0.1:{server.server_port}/", flush=True)
        try:
            server.serve_forever()
        except KeyboardInterrupt:
            pass
        finally:
            stop.set()
            thread.join()
