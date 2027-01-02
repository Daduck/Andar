"""Read-only study index. Only serve reviewed, hash-pinned projections."""
import argparse
import base64
import hashlib
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import ipaddress
import json
from pathlib import Path
import re
import socket
import threading
import time

WEB = Path(__file__).with_name("web")


def roadmap():
    section = (WEB.parent.parent/"PLAN.md").read_text(encoding="utf-8").split(
        "### Dashboard milestones\n", 1)[1].split("\n## ", 1)[0]
    rows = []
    for line in section.splitlines():
        if line.startswith(("| Storage |", "| Platform |")):
            track, step, state, detail = (s.strip() for s in line.strip("|").split("|"))
            require(state in ("Verified", "Active", "Open", "Planned", "Blocked", "Optional", "Deferred"))
            rows.append([track, step, state, detail])
    require(len({(r[0], r[1]) for r in rows}) == len(rows) and len(rows) > 1)
    return json.dumps(rows, ensure_ascii=False).encode()


STUDIES = {"5b": "panels", "5a": "pressure", "4g": "native", "e7": "pools", "e6": "pools",
           "5c": "cells", "7a": "cells", "7b": "cells"}
SCHEDULED = ("7d.4", "7d.4c", "7d.4d", "7d.5")
PROCESS = ("7d.6", "7d.6c")
ENDURANCE = ("7d.7", "7d.7b", "7d.8", "7d.8b")
SECTIONS = {"/roadmap/", "/machines/", "/experiments/"} | {
    f"/experiments/{step}/" for step in ("6a.1", "6a.2", "6b", "6b.1", "7c.1", "7c.2", "7c.2b", "7c.3",
                                         "7d", "7d.1", "7d.2", "7d.3", *SCHEDULED, *PROCESS, *ENDURANCE)
}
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
            if data.get("observer"):
                fields.add("followup")
                if data.get("followup"):
                    fields.add("exposure")
                    if data.get("exposure"):
                        fields.add("guest")
                        if data.get("guest"):
                            fields.add("guarded")
        elif STUDIES[key] != "cells":
            fields.update(("campaigns", "searches"))
        if (data.get("version") != 1 or not data.get(STUDIES[key]) or data.keys()-fields
                or data.get("campaigns") or data.get("searches")):
            raise ValueError("unexpected projection")
        result["/"+key+"/progress.json"] = raw
    return result


def archive_routes(root, studies):
    """Attach only the history of the same reviewed study set to loopback."""
    from .edition import encode, projection
    from .preview import routes
    files = routes(root)
    prefix = "/dashboard" if "/dashboard/" in files else ""
    if set(studies) != {"/"+key+"/progress.json" for key in STUDIES}:
        raise ValueError("archive requires all studies")
    for key in STUDIES:
        path = f"/{key}/progress.json"
        if encode(projection(key, studies[path])) != files[prefix+path]:
            raise ValueError("archive projections differ")
    return {path.removeprefix(prefix):raw for path, raw in files.items()
            if path == prefix+"/history.json" or path.startswith(prefix+"/history/")}


def private_lan(value):
    interface = ipaddress.IPv4Interface(value)
    network = interface.network
    if (network.prefixlen != 24 or interface.ip in (network.network_address, network.broadcast_address)
            or not any(network.subnet_of(ipaddress.IPv4Network(cidr))
                       for cidr in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16"))):
        raise ValueError("use a private IPv4 host address with /24")
    return interface


def require(valid):
    if not valid:
        raise ValueError("invalid fleet signal")


# Public-to-owner labels only. Raw supervisor observations remain on loopback.
JOB_PHASES = {"6a.2", "6b.1", "7c.2b", "7c.3", "7d", "E8.1"}
JOB_CAUSES = {"activity", "cpu", "display", "memory", "disk", "power", "unknown", "gap",
              "runner", "andar", "build", "install", "media", "python", "vm", "review", "window"}


def validate_sample(row):
    require(type(row) is dict and set(row)-{"vm_check"} == {
        "at", "cpu", "total", "free", "reason", "gate", "tools", "job"})
    require(type(row["at"]) is int and 0 < row["at"] < 10**10)
    if "vm_check" in row:
        vm = row["vm_check"]
        require(type(vm) is dict and set(vm) == {"at", "version", "powered_off"})
        require(type(vm["at"]) is int and 0 < vm["at"] <= row["at"])
        require(vm["powered_off"] is True and type(vm["version"]) is str and
                re.fullmatch(r"[0-9]{1,3}\.[0-9]{1,3}\.[0-9]{1,3}", vm["version"]))
    require(row["cpu"] is None or type(row["cpu"]) in (int, float) and 0 <= row["cpu"] <= 100)
    require(type(row["free"]) is type(row["total"]) is int and
            0 <= row["free"] <= row["total"] <= 2**24 and row["total"] > 0)
    require(row["reason"] in ("power", "memory", "disk", "cpu", "display", "activity", "busy",
                              "controller", "unknown", "idle"))
    require((row["gate"] is None or type(row["gate"]) is bool)
            and (row["gate"] is True) == (row["reason"] == "idle"))
    tools = row["tools"]
    require(type(tools) is dict and set(tools) == {"python", "rust", "docker"})
    require(all(v in ("unknown", "available", "missing", "denied", "unavailable") for v in tools.values()))
    job = row["job"]
    if job is not None:
        fields = {"study", "done", "total", "state", "at"}
        require(type(job) is dict and set(job) in (fields, fields | {"since", "wait", "cause"}))
        if "since" in job:
            require(job["study"] in JOB_PHASES and job["state"] in
                    ("running", "paused", "waiting", "interrupted", "recorded", "failed", "finished"))
            require(type(job["since"]) is type(job["at"]) is int and 0 < job["since"] <= job["at"])
            require(job["wait"] is None or type(job["wait"]) is int
                    and 0 <= job["wait"] <= job["at"]-job["since"])
            require(job["cause"] is None or job["cause"] in JOB_CAUSES)
            require(job["state"] != "recorded" or job["done"] == job["total"])
        else:
            require(job["study"] in STUDIES and job["state"] in
                    ("running", "paused", "waiting", "failed", "finished"))
        require(type(job["done"]) is type(job["total"]) is int and
                0 <= job["done"] <= job["total"] <= 10**7 and job["total"] > 0)
        require(type(job["at"]) is int and 0 < job["at"] <= row["at"])
        require(job["state"] != "finished" or job["done"] == job["total"])
        require(job["state"] in ("finished", "failed", "interrupted", "recorded") or row["gate"] is not True)


def validate_status(data):
    require(type(data) is dict and set(data) == {"version", "checked", "machines", "studies"})
    require(type(data["version"]) is int and data["version"] == 1 and
            type(data["checked"]) is int and 0 < data["checked"] < 10**10)
    require(data["studies"] == list(STUDIES))
    require(type(data["machines"]) is dict and set(data["machines"]) == {"north", "west", "south"})
    for details in data["machines"].values():
        require(type(details) is dict and set(details) == {"sample", "reachable"})
        require(details["reachable"] is None or type(details["reachable"]) is bool)
        row = details["sample"]
        if row is not None:
            validate_sample(row)
            require(row["at"] <= data["checked"])
        else:
            require(details["reachable"] is not True)
    return data


def read_status(path):
    require(path.stat().st_size <= 4096)
    return validate_status(json.loads(path.read_bytes()))


def status(studies, sample):
    at, west, south = sample
    fresh = 0 <= time.time()-at < 180
    peers = [v if fresh and type(v) is bool else None for v in (west, south)]
    return json.dumps(dict(studies=[path.split("/")[1] for path in studies],
                           checked=at if fresh else None, peers=peers)).encode()


def local_tasks(path):
    """Separate operator observations. No addresses, command lines or free text."""
    with path.open("rb") as stream:
        raw = stream.read(4097)
    require(len(raw) <= 4096)
    data = json.loads(raw)
    require(type(data) is dict and data.keys() <= {"north", "west", "south"})
    for task in data.values():
        require(type(task) is dict and set(task) == {
            "study", "state", "at", "since", "done", "total", "wait", "interruptions"})
        require(task["study"] in ("6a.1", "6b", "7c.1", "7d")
                and task["state"] in ("waiting", "running", "paused", "failed", "finished"))
        for key in ("at", "since", "done", "total", "wait", "interruptions"):
            require(type(task[key]) is int and 0 <= task[key] < 10**10)
        require(0 < task["since"] <= task["at"] and task["done"] <= task["total"]
                and task["total"] > 0 and task["wait"] <= task["at"]-task["since"])
        require(task["state"] != "finished" or task["done"] == task["total"])
    return data


def forwarding(folder, rehearsal):
    """Local progress only. Never return journal contents, identifiers or verdicts."""
    from . import activity, forward_units, range_cost

    def bounded(path):
        with path.open("rb") as stream:
            data = stream.read(16385)
        require(len(data) <= 16384)
        return data

    def unit(name):
        base = folder/name
        if not base.exists():
            return dict(state="missing")
        entries = {p.name for p in base.iterdir()}
        require(entries in ({"1"}, {"1", "2"}))
        prior = None
        for attempt in range(1, len(entries)+1):
            path = base/str(attempt)
            host = path/"host.log"
            raw = bounded(host)
            report = activity.diagnose_bytes(raw, cost=True, unit=name)
            state = report["state"]
            if raw:
                request = json.loads(bounded(path/"runs"/"trial"/"request.json"))
                identity = (dict(name=name, attempt=attempt, study="local-rehearsal") if rehearsal
                            else range_cost.unit_identity(name, attempt, request["unit"]))
                require(request["unit"] == identity and type(request["unit"]["attempt"]) is int
                        and (request["nonce"] == "0"*32) == rehearsal
                        and raw.startswith(request["nonce"].encode("ascii")+b":"))
            if state in ("empty", "incomplete") and not 0 <= time.time()-host.stat().st_mtime < 180:
                state = "stale"
            if state in ("probe", "awaiting verification"):
                state = "recorded"
            if attempt == len(entries):
                return dict(state=state, done=report["completed"], attempt=attempt, prior=prior)
            require(state in ("active", "busy", "gap", "unknown"))
            prior = state

    rows = {}
    for name in forward_units.UNITS:
        try:
            rows[name] = unit(name)
        except (OSError, ValueError, TypeError, KeyError, RecursionError):
            rows[name] = dict(state="invalid")
    return dict(rehearsal=rehearsal, units=rows)


def public_policy(page):
    styles = page.split(b"<style>")[1].split(b"</style>")[0]
    pin = base64.b64encode(hashlib.sha256(styles).digest()).decode()
    return (f"default-src 'none'; style-src 'sha256-{pin}'; img-src data:; "
            "frame-ancestors 'none'; base-uri 'none'; form-action 'none'")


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
            try:
                sample = read_status(srv.signal) if srv.signal else srv.sample()
            except (OSError, ValueError, RecursionError, TypeError):
                return self.send_error(503)
            if isinstance(sample, dict):
                data = json.dumps(validate_status(sample), allow_nan=False).encode()
            else:
                data = status(srv.studies, sample)
        elif self.path == "/operations.json" and srv.operations:
            from .operations import history
            try:
                data = json.dumps(history(srv.operations)).encode()
            except (OSError, ValueError, RecursionError, TypeError):
                return self.send_error(503)
        elif self.path == "/tasks.json" and srv.tasks:
            try:
                data = json.dumps(local_tasks(srv.tasks)).encode()
            except (OSError, ValueError, RecursionError, TypeError):
                return self.send_error(503)
        elif self.path == "/forwarding.json" and srv.matrix:
            data = json.dumps(forwarding(*srv.matrix)).encode()
        elif self.path in srv.archive:
            data = srv.archive[self.path]
        elif self.path in srv.studies:
            data = srv.studies[self.path]
            suffix = ".html" if self.path.endswith("/") else Path(self.path).suffix
            mime = MIME.get(suffix, mime)
        elif "/dashboard/" in srv.studies and self.path == "/dashboard":
            self.send_response(308)
            self.send_header("Location", "/dashboard/")
            self.end_headers()
            return
        elif "/history.json" in srv.studies or "/dashboard/" in srv.studies:
            return self.send_error(404)
        elif self.path == "/roadmap.json":
            data = roadmap()
        elif self.path == "/history.json":
            data = b"[]"
        else:
            asset = ASSETS.get(self.path)
            overview = self.path == "/" or self.path in SECTIONS
            if overview:
                asset = "home.html"
            elif self.path.endswith("/") and self.path+"progress.json" in srv.studies:
                asset = "home.html" if STUDIES[self.path.strip("/")] in {"panels", "cells"} else "index.html"
            if not asset:
                return self.send_error(404)
            data = (WEB/asset).read_bytes()
            if srv.matrix and overview:
                data = data.replace(b"<body>", b"<body data-matrix>")
            if srv.operations and overview:
                data = data.replace(b"<body", b"<body data-operations", 1)
            if srv.tasks and overview:
                data = data.replace(b"<body", b"<body data-tasks", 1)
            mime = MIME[Path(asset).suffix]
        self.send_response(200)
        self.send_header("Content-Type", mime+"; charset=utf-8")
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.send_header("X-Fresh", "1")
        self.send_header("X-Content-Type-Options", "nosniff")
        policy = ("default-src 'self'; object-src 'none'; frame-ancestors 'none'; "
                  "base-uri 'none'; form-action 'none'")
        if self.path == "/" and "/dashboard/" in srv.studies:
            policy = public_policy(data)
        self.send_header("Content-Security-Policy", policy)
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


def listener(studies, port, lan=None, sample=lambda: (0, None, None), matrix=None,
             *, signal=None, tasks=None, operations=None, archive=None):
    if matrix or signal or tasks or operations or archive:
        require(not lan and "/dashboard/" not in studies and "/history.json" not in studies)
    history = archive_routes(archive, studies) if archive else {}
    server = DashboardServer((str(lan.ip) if lan else "127.0.0.1", port), Reader)
    server.archive = history
    server.operations = operations
    server.matrix, server.signal, server.tasks = matrix, signal, tasks
    server.lan, server.studies, server.sample = lan, studies, sample
    return server


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("--port", type=int, default=8789)
    parser.add_argument("--lan", type=private_lan)
    parser.add_argument("--matrix", type=Path, help="local 7c.1 transcript tree, loopback only")
    parser.add_argument("--rehearsal", action="store_true", help="expect reserved local probe tickets")
    parser.add_argument("--signal", type=Path, help="validated fleet status file, loopback only")
    parser.add_argument("--archive", type=Path, help="matching immutable edition for loopback history")
    parser.add_argument("--tasks", type=Path, help="local study observations, loopback only")
    parser.add_argument("--operations", type=Path, help="private observation directory, loopback only")
    args = parser.parse_args()
    if args.rehearsal and not args.matrix or args.matrix and not args.matrix.is_dir():
        parser.error("provide an existing --matrix directory")
    studies = read_studies(args.root)
    matrix = (args.matrix, args.rehearsal) if args.matrix else None
    with listener(studies, args.port, matrix=matrix, signal=args.signal, tasks=args.tasks,
                  operations=args.operations, archive=args.archive) as local:
        if args.lan:
            remote = listener(studies, args.port, args.lan)
            threading.Thread(target=remote.serve_forever, daemon=True).start()
        print(f"http://127.0.0.1:{local.server_port}/", flush=True)
        local.serve_forever()
