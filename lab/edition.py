"""Build an immutable private edition from reviewed projections. Never copy a directory."""
import argparse
from datetime import date
import hashlib
import json
from pathlib import Path
import re
from statistics import quantiles
import tempfile

from . import dashboard as d

HEADERS = """/*
  X-Fresh: 1
  X-Content-Type-Options: nosniff
  Referrer-Policy: no-referrer
  Cache-Control: private, no-store, no-transform
  X-Robots-Tag: noindex, nofollow
  Content-Security-Policy: default-src 'self'; object-src 'none'; frame-ancestors 'none'; base-uri 'none'; form-action 'none'
"""


def encode(x):
    return json.dumps(x, sort_keys=True, separators=(",", ":"), allow_nan=False).encode()


def digest(raw):
    return hashlib.sha256(raw).hexdigest()


def strict(raw):
    def pairs(items):
        data = dict(items)
        if len(data) != len(items):
            raise ValueError("duplicate key")
        return data
    data = json.loads(raw, object_pairs_hook=pairs)
    encode(data)
    return data


def fields(data):
    keys = set()

    def scan(value, path):
        if isinstance(value, dict):
            for name, child in value.items():
                scan(child, path+(name,))
        elif isinstance(value, list):
            for child in value:
                scan(child, path+("[]",))
        elif isinstance(value, str) and (len(value) > 160 or
              re.search(r"@|\\|://|^/|\.\./|[0-9a-f]{24}|(?:\d+\.){3}|[\x00-\x1f]", value, re.I)):
            raise ValueError("unexpected private text")
        keys.add((path, type(value).__name__))

    scan(data, ())
    return digest(encode(sorted(keys)))


def projection(key, raw):
    row = strict(raw)
    if key == "5a":
        for host in row["pressure"]["hosts"]:
            host["revision"] = "reviewed" if host.get("revision") else None
    if key == "5b":
        row.pop("digest")
    return row


def projections(source, approvals):
    # A separate exact-byte approval binds every nested key and value.
    studies = d.read_studies(source)
    if set(approvals) != set(d.STUDIES) or len(studies) != len(d.STUDIES):
        raise ValueError("require all eight approved views")
    results = {}
    for key, pin in approvals.items():
        raw = studies[f"/{key}/progress.json"]
        if len(raw) >= 25*1024**2 or pin != digest(raw):
            raise ValueError("unapproved study")
        results[key] = projection(key, raw)
    return results


def review(source, approvals, shapes):
    results = projections(source, approvals)
    if shapes != {key: fields(row) for key, row in results.items()}:
        raise ValueError("unapproved field shape")
    return results


def asset(name):
    # Git checkouts may use different line endings even on the same host.
    return (d.WEB/name).read_text(encoding="utf-8").encode()


def timeline(studies, dates):
    """Fixed labels and a separate comparison for each workload and reference."""
    events = []

    def add(key, layer, title, reference, value, band=None, verdict=None):
        events.append(dict(key=key, day=dates[key], layer=layer, title=title,
                           reference=reference, value=value, band=band, verdict=verdict))

    sustained = studies["e6"]["pools"][0]["sustained"]
    add("e6", "Fleet", "Two-host study", "Six-hour window",
        f'{len(sustained["campaigns"])} campaigns')
    for window in studies["e7"]["pools"][0]["scale"]["windows"]:
        add("e7", "Fleet", "Fixed window", f'{window["size"]} machines · after-cutoff work excluded',
            f'{window["completed"]} completed')
    builds = studies["4g"]["native"]
    add("4g", "File", "Blood vs Rust", "Development cells · two Windows machines",
        f'{sum(len(b["completed"]) for b in builds if b["study"]=="development")} cells',
        verdict="Rust retained")
    for number, host in enumerate(studies["5a"]["pressure"]["hosts"], 1):
        for row in host["comparisons"]:
            if (row["stage"], row["condition"], row["clients"]) == ("primary", "pressure", 8):
                for key, label in (("p99", "Lookup p99"), ("rate", "Throughput")):
                    s = row[key]
                    add("5a", "SQL", label, f'Host {number} · 8 clients · scan vs lookup only',
                        "5 pairs", [s["low"], s["median"], s["high"]], s["outcome"])
        if not host["rows"]:
            add("5a", "SQL", f"Host {number}", "No accepted run", "Unavailable")
    chosen = next(r for r in studies["5b"]["panels"]["db100-d16"] if r["arm"] == "prefer")
    for metric, title, ref in (("cost", "Modeled cost", "paired"), ("worst", "Worst p99", "interference")):
        add("5b", "Model", title, "100 databases · priority vs " +
            ("point reads" if ref=="paired" else "no report"), "5 seeds",
            chosen[ref]["bands"][metric], "Simulation")
    cell = next(c for c in studies["5c"]["cells"] if c["narrow"] and c["depth"]==16 and c["stride"]==1)
    add("5c", "Guest", "Direct bytes", "Scan · depth 16 · 512 B vs 4 KiB rounding",
        "5 pairs", quantiles(cell["guest"]["changes"], n=4, method="inclusive"), "Guest only")
    pages = studies["7a"]["cells"]
    add("7a", "File", "Snapshot verification", "Two frozen exports",
        f'{sum(c["pages"] for c in pages)} pages')
    for cache in pages[0]["cache"]:
        add("7a", "File", "LRU hits", f'{cache["cap"]} MiB · {pages[0]["method"]} residency replay',
            f'{cache["hits"]} / {cache["hits"]+cache["misses"]}')
    traces = studies["7b"]["observer"]
    for row in traces:
        add("7b", "SQL", "Observer cost", f'{row["method"]} · {row["width"]} KiB vs stock',
            "5 pairs", row["band"], row["verdict"])
    add("7b", "File", "Offline replay", "Completed pages · repeats included",
        f'{sum(r["replayed"] for r in traces):,} pages')
    return sorted(events, key=lambda x:x["day"], reverse=True)


def failed_pairs(row):
    if (any(type(row[k]) is not list or len(row[k]) != 3 for k in ("noise", "matched")) or
            any(type(n) not in (int, float) or n < 0 for n in row["noise"]) or
            any(type(m) is not bool for m in row["matched"])):
        raise ValueError("stock pairs")
    return sum(n > 5 or not matched for n, matched in zip(row["noise"], row["matched"]))


def observer_updates(followup, original_day, source, *, sustained=False, guest=False, guarded=False):
    if guest and not sustained:
        raise ValueError("guest requires sustained reads")
    heap, minimum = (4425, 3319) if guest else (1770, 1328)
    if set(followup) != ({"day", "cells", "activity"} if guarded else {"day", "cells"}):
        raise ValueError("follow-up fields")
    if guarded:
        log = followup["activity"]
        if (not guest or set(log) != {"members", "samples", "max_gap_ms"}
                or any(type(v) is not int for v in log.values()) or log["members"] != 48
                or log["samples"] < 144 or not 0 <= log["max_gap_ms"] <= 500):
            raise ValueError("host activity")
    day, rows = followup["day"], followup["cells"]
    if date.fromisoformat(day).isoformat() != day or day < original_day:
        raise ValueError("follow-up review date")
    if [(r["method"], r["width"]) for r in rows] != [
            (m, w) for m in ("sync", "worker") for w in (8, 128)]:
        raise ValueError("follow-up cells")
    failures, exposed = 0, True
    names = {"stream", "cold"} if sustained else {"noise", "matched"}
    for row in rows:
        if (set(row) != names | {"method", "width", "records", "pairs", "faults", "replayed"} or
                any(type(row[k]) is not int or row[k] <= 0
                    for k in ("records", "pairs", "faults", "replayed")) or
                row["records"] != 2*row["pairs"] + row["faults"]):
            raise ValueError("follow-up counts")
        if not sustained:
            failures += failed_pairs(row)
            continue
        for key, floor in (("stream", minimum), ("cold", heap)):
            profile = row[key]
            if (set(profile) != {"noise", "matched", "low", "high", "observed"} or
                    any(type(profile[k]) is not int or not 0 <= profile[k] <= heap
                        for k in ("low", "high", "observed")) or profile["low"] > profile["high"]):
                raise ValueError("read exposure")
            exposed &= min(profile["low"], profile["observed"]) >= floor
            failures += failed_pairs(profile)
    common = dict(key="7b", day=day, source=source, band=None)
    study = "7b.2" if sustained else "7b.1"
    workload = "32 scans · stream and cold" if sustained else "64 scans"
    if guest:
        study = "7b.2 · Guarded guest" if guarded else "7b.2 · Independent guest"
        workload = "1 million rows · 16 MiB · match every scan"
    verdict = "Unstable" if failures else "Stable"
    if guest and not guarded:
        verdict += " · Diagnostic only"
    if not exposed:
        verdict += " · Insufficient reads"
    return [
        dict(common, layer="SQL", title=study+" · Stock stability",
             reference=workload+" · same work and at most 5% variation",
             value=f"{failures} of {24 if sustained else 12} pairs failed", verdict=verdict),
        dict(common, layer="File", title=study+" · Binary capture",
             reference="Offline replay · four correctness checks",
             value=f'{sum(r["replayed"] for r in rows):,} pages', verdict="No candidate timing"),
    ]


def package(roots, approval):
    if not roots or len(roots) != len(approval):
        raise ValueError("missing edition")
    files = {path.lstrip("/"): asset(name) for path, name in d.ASSETS.items()}
    files["_headers"] = HEADERS.encode()
    files["roadmap.json"] = d.roadmap()
    home = asset("home.html")
    files["index.html"] = home
    for path in sorted(d.SECTIONS):
        files[path[1:]+"index.html"] = home
    archive = asset("index.html")
    events, known = [], set()
    for source, record in zip(roots, approval):
        if set(record) != {"pins", "dates", "shapes"} or set(record["dates"]) != set(d.STUDIES):
            raise ValueError("manifest")
        dates = record["dates"]
        if any(date.fromisoformat(v).isoformat() != v for v in dates.values()):
            raise ValueError("review date")
        studies = review(source, record["pins"], record["shapes"])
        changed = set()
        for key, study in studies.items():
            raw = encode(study)
            fingerprint = digest(raw)
            files[key+"/progress.json"] = raw
            files[key+"/index.html"] = home if d.STUDIES[key] in ("cells", "panels") else archive
            files[f"history/{key}/{fingerprint}.json"] = raw
            # Each finding links to its first complete snapshot, even after later additions.
            if key == "7b" and "followup" in study:
                base = study.copy()
                source_id = fingerprint
                if "guarded" in base:
                    guarded = base.pop("guarded")
                    if ("guarded", fingerprint) not in known:
                        events.extend(observer_updates(guarded, base["guest"]["day"], source_id,
                                                       sustained=True, guest=True, guarded=True))
                        known.add(("guarded", fingerprint))
                    fingerprint = digest(encode(base))
                if "guest" in base:
                    guest = base.pop("guest")
                    if ("guest", fingerprint) not in known:
                        events.extend(observer_updates(guest, base["exposure"]["day"], source_id,
                                                       sustained=True, guest=True))
                        known.add(("guest", fingerprint))
                    fingerprint = digest(encode(base))
                if "exposure" in base:
                    newer = base.pop("exposure")
                    if ("7b.2", fingerprint) not in known:
                        events.extend(observer_updates(newer, base["followup"]["day"], source_id,
                                                       sustained=True))
                        known.add(("7b.2", fingerprint))
                    fingerprint = digest(encode(base))
                extra = base.pop("followup")
                if ("7b.1", fingerprint) not in known:
                    events.extend(observer_updates(extra, dates[key], source_id))
                    known.add(("7b.1", fingerprint))
                fingerprint = digest(encode(base))
            if (key, fingerprint) not in known:
                known.add((key, fingerprint))
                changed.add(key)
        for event in timeline(studies, dates):
            key = event["key"]
            if key in changed:
                event["source"] = digest(files[key+"/progress.json"])
                events.append(event)
    files["history.json"] = encode(sorted(events, key=lambda item:item["day"], reverse=True))
    return files


def route_type(path):
    return d.MIME.get(".html" if path.endswith("/") else Path(path).suffix, "application/json")


def split_site(files):
    """Only the fixed presentation page can occupy the public path."""
    page = asset("public.html")
    headers = ("/\n  Content-Security-Policy: " + d.public_policy(page) +
               "\n  X-Content-Type-Options: nosniff\n  Referrer-Policy: no-referrer\n"
               "  Cache-Control: no-cache, no-transform\n\n/dashboard" + HEADERS)
    site = {"index.html":page, "_headers":headers.encode()}
    for path, data in files.items():
        if path == "_headers":
            continue
        if path.endswith(".html"):
            data = data.replace(b'href="/', b'href="/dashboard/').replace(b'src="/', b'src="/dashboard/')
        site["dashboard/"+path] = data
    script = "dashboard/dashboard.js"
    if script in site:
        paths = ["/"+p.removesuffix("index.html") for p in site if p != "_headers"]
        inventory = encode({p:route_type(p) for p in [*paths, "/status.json"]})
        site[script] += b"\n" + asset("receipt.js") + b"\n" + asset("receipt-ui.js").replace(
            b"/* inventory */ null", inventory)
    return site


def install(files, out):
    checks = {name:digest(raw) for name, raw in files.items()}
    release = digest(encode(checks))
    out.mkdir(parents=True, exist_ok=True)
    target = out/release
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=out) as folder:
            stage = Path(folder)/"site"
            for name, raw in files.items():
                dest = stage/name
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_bytes(raw)
            stage.rename(target)
    actual = {}
    for p in target.rglob("*"):
        if p.is_symlink():
            raise ValueError("unexpected link")
        if p.is_file():
            actual[p.relative_to(target).as_posix()] = digest(p.read_bytes())
    if actual != checks:
        raise ValueError("changed edition")
    return target


def candidate(source, dates):
    pins = strict((source/"pins.json").read_bytes())
    rows = projections(source, pins)
    if set(dates) != set(rows):
        raise ValueError("review dates required for every projection")
    return dict(pins=pins, dates=dates, shapes={k: fields(v) for k, v in rows.items()})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("--split", action="store_true", help="Mount private files under /dashboard/")
    cli.add_argument("--candidate", action="store_true",
                     help="Read dates instead of approvals and write a new draft for review")
    cli.add_argument("review", type=Path)
    cli.add_argument("out", type=Path)
    cli.add_argument("sources", type=Path, nargs="+")
    args = cli.parse_args()
    records = strict(args.review.read_bytes())
    if args.candidate:
        draft = [candidate(s, dates) for s, dates in zip(args.sources, records, strict=True)]
        with args.out.open("xb") as file:
            file.write(encode(draft))
    else:
        files = package(args.sources, records)
        print(install(split_site(files) if args.split else files, args.out))
