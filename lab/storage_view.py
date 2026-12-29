"""Recheck local journals and export only numerical observations and fixed labels."""
import argparse
from pathlib import Path

from . import evidence as e, frozen, io_study, pressure, slot, visibility


def metrics(root, narrow=False):
    results = io_study.verify(root, narrow)
    out = []
    for r in results:
        for cell in r["cells"]:
            out.append(dict(cap=r["cap"], depth=cell["depth"], stride=cell["stride"], narrow=narrow,
                            verdict=cell["verdict"], process=cell["process"], guest=cell["guest"]))
    return results[0]["digest"], out


def export(io, width, pages, original, prepared, directory):
    digest, baseline = metrics(io)
    other, follow = metrics(width, True)
    e.require(digest == other, "different fixtures")
    raw = frozen.study(pages)
    fields = ("heap", "index", "pages", "padding", "observations", "unique", "plans")
    forks = [dict(method=m, cache=frozen.cached(pages/m, row), **{k: row[k] for k in fields})
             for m, row in raw.items()]
    counters = [dict(prepared=flag, **row) for flag, source in ((False, original), (True, prepared))
                for row in visibility.study(source, prepared=flag)]
    directory.mkdir(exist_ok=False, parents=True)
    for name, cells in (("5c", baseline+follow), ("7a", forks), ("7b", counters)):
        pressure.save(directory/(name+".json"), dict(version=1, cells=cells))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    for key in ("io", "width", "pages", "original", "prepared", "directory"):
        parser.add_argument(key, type=Path)
    with slot.exclusive():
        export(**vars(parser.parse_args()))
