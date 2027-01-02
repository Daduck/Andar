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
        shell = edition.digest((root/prefix/"index.html").read_bytes())
        early = {
            "aa7890359520ff0ba190d482bdbeb4752e49f7564efe4c322de8c4beda1929fc",
            "ef2caac4a2d3683ee5832309dd8177fc585ad109c69f77c06b91d7763239a11a",
        }
        if shell in early:
            sections.remove("experiments/7c.2b/index.html")
        # Preserve rollback for reviewed editions predating the queue study.
        before_queue = early | {
            "055777baa48664d8785323ee0b61f3e5ad60a38f58278120ad802db34e17fd4f",
            "1333325a79a8e41b72cf3b548b9a00e12bcbc556e1d1221b48a90fff6a93258c",
            "2da4ccca4607dc4bce2a572a178ec4193c0a35661623ea6d8352a4b74a52638c",
            "3632134facf61756f1ac1c899977ba5383c4a02764b26de8d7f11e64af6685fc",
            "36dc3f4529397943998679caa61f1adecf897815be8c38cb01f9b7d19ee79537",
            "40dd4767a0a2d17be9f272f4d464b5e31965b81b9b89e4db042930d55a6e4142",
            "5ed0118bb25fee95c634272c75df1a298ece2131f53dad2fb7b097046158f43f",
            "6b6b4f4ad2b82989c1d0d67ccab6b124098e4d76097b969a46bbe0fa592869c7",
            "c8c7af5064091df02bca578823c0af8ee7522395345348bb85adec4f6ef25717",
            "d9ae000035684fa6dd9129674a7955ab64946624d269ba6aec16f05d45eb2f08",
        }
        if shell in before_queue:
            for step in ("7d.1", "7d.2", "7d.3"):
                sections.remove(f"experiments/{step}/index.html")
        before_scheduled = before_queue | {
            "05308bb267c49bfbc4af65cd777ea86ccc32cfb02583906289b9aacf40389611",
            "f5ef68a28a625964b364d43ecc9248129759b455f0d87aef73a793ea8c127270",
        }
        if shell in before_scheduled:
            for step in d.SCHEDULED:
                sections.remove(f"experiments/{step}/index.html")
        before_process = before_scheduled | {
            "238cd33ccafa9414da14659f445520e973bfd75ae02791d80f5ab3b81ec9358a",
            "65aa4000b3f37f5766a93fa6a666cbdc3ad7f0144b9b4e7b274ec6e6e1d22323",
        }
        if shell in before_process:
            for step in d.PROCESS:
                sections.remove(f"experiments/{step}/index.html")
        if shell in before_process or shell in {
            "25239c5d676b4d992c9bbc8cc48208befde17078a7c0b03e553b117c1fddaacf",
            "766f0abc22660971bd7e2022cb724ce544997be6fdc580e2d3e7fdf7aeb5764c",
        }:
            for step in d.ENDURANCE:
                sections.remove(f"experiments/{step}/index.html")
        elif shell in {
            "07a94c82f9c4d240e32e11700997baf4b5b67ef22c40e30121666f58dd9cd615",
            "6e381436fa77aac41e342bf11171e6ee5eb54517dadd6e6d4a8c232214a78d8e",
            "70d9b958d9808218e4c44fe0834e8bdc07499217059393f5de8ab0a4d3ee4f4b",
            "837fa368c0e374dfc9be4a77e809844ef6011f0945daddedb547e787a1f8d166",
            "ec97d0fc071cdfeef17ea3fd9fc050365b4b1e3814049ef3aa4d938b347c6e79",
            "eeb9ed441eff91f2aa2a56d18634e5492e299dfb8ecdb1db509e9bac92ac57f3",
            "efdec1766a06ba4c57b14c691345dfa6cbbf845d8808d24059ed199342ca6534",
            "f11cffcb02ba1ad7cf41d933d74719d1402d48a9b1f0edbfdb3d76c95bfba13b",
        }:
            # Reviewed endurance editions predate the finite pause controls.
            sections.remove("experiments/7d.8/index.html")
            sections.remove("experiments/7d.8b/index.html")
        elif shell in {
            "acbff2d3a880edbd5ed72b5a83fa830b099a64de0c3c851b750e5969d6c42c4c",
            "127d049c96ead1ab2506de0e58e33c412d74846cc646c3522b7f29ea8e4773b6",
        }:
            # The first finite controls predate the reader study.
            sections.remove("experiments/7d.8b/index.html")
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
