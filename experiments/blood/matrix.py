"""Print aggregate 4g Markdown from local journals and Rust transfer controls."""
import argparse
import json
from pathlib import Path
import sqlite3
from contextlib import closing

from audit import audit, language, require


def transfer(path, delta):
    rows = list(map(json.loads, path.read_text(encoding="utf-8").splitlines()))
    require(len(rows) == 120, "missing transfer members")
    pins, cells = {}, []
    for name in ("mixed", "repeat"):
        for depth in (1, 16):
            panel = []
            for stage, pair, side, label in language.schedule():
                row = rows.pop(0)
                index = int(label == "blood")  # second arm is modified Rust here
                require((row["workload"], row["depth"], row["index"]) == (name, depth, index)
                        and row["slots"] == 4047 and row["bytes"] == 33548911+index*delta
                        and row["binary"] == pins.setdefault(index, row["binary"]), "transfer binding")
                require((row["stage"], row["pair"], row["side"]) == (stage, pair, side), "order")
                panel.append(dict(row, engine=label))
            cells.append(language.summarize(panel, name, depth))
    require(pins[0] != pins[1], "identical arms")
    return cells


def display(s):
    if s["median"] is None:
        return "—"
    tag = {"improved": "gain", "regressed": "loss", "unchanged": "flat", "inconclusive": "?"}
    band = "—" if s["tolerance"] is None else f'{s["tolerance"]:.2f}'
    return (f'{s["median"]:+.2f} [{s["low"]:+.2f}, {s["high"]:+.2f}] '
            f'±{band} {tag[s["outcome"]]}')


def render(columns, keys):
    headers = list(columns)
    groups = list(columns.values())
    for key in keys:
        print(f"\n### {key.replace('_', ' ')}\n")
        print("| Workload | Depth | " + " | ".join(headers) + " |")
        print("|---|---:|" + "---|"*len(headers))
        for cells in zip(*groups, strict=True):
            labels = {(c["workload"], c["depth"]) for c in cells}
            require(len(labels) == 1, "mismatched rows")
            name, depth = labels.pop()
            print(f"| {name} | {depth} | " + " | ".join(display(c["scores"][key]) for c in cells) + " |")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("oracle", "diagnostic", "first", "second", "links", "handles1", "handles2"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    roots = [args.diagnostic, args.first, args.second]
    groups = [audit(root, args.oracle.resolve(strict=True)) for root in roots]
    require([g["study"] for g in groups] == ["diagnostic", "development", "development"], "study")
    pins, hosts = set(), []
    for root in roots:
        with closing(sqlite3.connect((root/"history.sqlite").resolve().as_uri()+"?mode=ro", uri=True)) as db:
            meta = json.loads(db.execute("SELECT data FROM native WHERE seq=0").fetchone()[0])
            pins.add((meta["rust"], meta["blood"], language.source_group(meta["implementation"])))
            hosts.append(meta["host"])
    require(len(pins) == 1 and hosts[0] == hosts[1] != hosts[2], "study identity")
    print("""# 4g paired estimates

See the [interpretation](results.md) and [protocol](file-protocol.md).
All entries are local percentage improvements. Higher throughput and
hit counts are better. Lower is better for the remaining metrics.
Each entry shows the median, inclusive quartiles in brackets, then
the larger A/A noise bound and the verdict. A question mark means
inconclusive. A dash means no relative estimate. D1 hits and requested
bytes use exact counts. Decisions precede rounding.

## Blood relative to Rust
""".rstrip())
    render({"Windows 1": groups[1]["completed"], "Windows 2": groups[2]["completed"]}, language.METRICS)
    print("\n## Diagnostic depth four\n")
    for key, s in groups[0]["completed"][0]["scores"].items():
        print(f"- Mixed on Windows 1, {key.replace('_', ' ')} {display(s)}")
    print("\n## Modified Rust relative to original Rust")
    render({"Links 1": transfer(args.links, -32376), "Handles 1": transfer(args.handles1, 120),
            "Handles 2": transfer(args.handles2, 120)},
           ("requests_per_second", "A_p99_ns", "cpu_seconds", "file_bytes"))


if __name__ == "__main__":
    main()
