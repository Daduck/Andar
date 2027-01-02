"""Serve only an integrity-checked edition and a separate, bounded status file."""
import argparse
from pathlib import Path
import re

from . import dashboard as d, edition


def routes(root):
    checks, result = {}, {}
    allowed = {"index.html", "history.json", "roadmap.json"}
    # Earlier pinned editions predate the section routes. Require the whole
    # set for new editions and serve only the same reviewed dashboard shell.
    sections = {path[1:]+"index.html" for path in d.SECTIONS}
    allowed.update(s[1:] for s in d.ASSETS)
    allowed.update(f"{s}/{name}" for s in d.STUDIES for name in ("progress.json", "index.html"))
    prefix = "dashboard/" if (root/"dashboard").is_dir() else ""
    if any((root/prefix/name).exists() for name in sections):
        # The first permanent editions have no 7c.2b section. Only their
        # exact dashboard shells may use the previous route inventory.
        if edition.digest((root/prefix/"index.html").read_bytes()) in {
            "aa7890359520ff0ba190d482bdbeb4752e49f7564efe4c322de8c4beda1929fc",
            "ef2caac4a2d3683ee5832309dd8177fc585ad109c69f77c06b91d7763239a11a",
        }:
            sections.remove("experiments/7c.2b/index.html")
        allowed.update(sections)
    allowed = {prefix+name for name in allowed} | {"index.html", "_headers"}
    for source in root.rglob("*"):
        path = source.relative_to(root).as_posix()
        d.require(not source.is_symlink())
        if not source.is_file():
            continue
        d.require(path in allowed or re.fullmatch(prefix+r"history/[a-z0-9]+/[a-f0-9]{64}\.json", path))
        data = source.read_bytes()
        checks[path] = edition.digest(data)
        if path != "_headers":
            result["/"+path.removesuffix("index.html")] = data
    d.require(allowed <= checks.keys() and root.name == edition.digest(edition.encode(checks)))
    for name in sections:
        if prefix+name in checks:
            d.require(checks[prefix+name] == checks[prefix+"index.html"])
    if prefix:
        fixed = edition.split_site({})
        d.require(checks["index.html"] == edition.digest(fixed["index.html"]))
        # Retain exact pre-no-transform editions for replay and rollback.
        d.require(checks["_headers"] in {
            edition.digest(fixed["_headers"]),
            "7c014eb0ad0af8b1e2e63a77d109db4d6ddf060c2198cd90faf2d33a3c972923",
        })
    return result


def signal(path):
    try:
        return d.read_status(path)
    except (OSError, ValueError, TypeError):
        return dict(version=1, checked=1, studies=list(d.STUDIES),
                    machines={name:dict(sample=None, reachable=None)
                              for name in ("north", "west", "south")})


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("edition", type=Path)
    cli.add_argument("status", type=Path)
    cli.add_argument("--port", type=int, default=8791)
    args = cli.parse_args()
    with d.listener(routes(args.edition), args.port, sample=lambda: signal(args.status)) as srv:
        print("Serving edition on loopback", args.port, flush=True)
        srv.serve_forever()
