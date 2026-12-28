"""Format an offline 5a monitor export for manual review before publication."""
import argparse
import json
from pathlib import Path
from statistics import median

from . import evidence as e


def cell(item):
    return f'{item["stage"]} / {item["condition"]} / {item["clients"]}'


def table(head, rows):
    def line(items):
        return "| " + " | ".join(map(str, items)) + " |"
    yield line(head)
    yield line(["---"]*len(head))
    for row in rows:
        yield line(row)
    yield ""


def series(values, digits=2):
    return ", ".join("?" if v is None else f"{v:.{digits}f}" for v in values)


def effects(groups):
    for group in groups:
        for key, label, factor in (("p99", "p99 µs", 1), ("rate", "done/s", 1),
                                   ("scan_seconds", "scan ms", 1000)):
            if key not in group:
                continue
            s = group[key]
            yield (cell(group), label, series([s["left"]*factor, s["right"]*factor]),
                   series(s["changes"], 3), series([s["low"], s["median"], s["high"]], 3),
                   f'{s["tolerance"]:.3f}', s["outcome"]+(" (material)" if s["material"] else ""))


def delays(groups):
    for group in groups:
        r = group["recovery"]
        yield (cell(group), series(r["left"], 0), series(r["right"], 0),
               r["tolerance"] if r["tolerance"] is not None else "?", r["outcome"],
               series(group["extra_seconds"], 3))


def counters(rows):
    for stage in ("primary", "confirm", "ram", "buffers", "serial_io", "light", "continuous", "scan", "load", "parallel"):
        for target in ("resident", "cached", "pressure"):
            for clients in (0, 1, 8):
                selected = [r for r in rows if (r["stage"], r["target"], r["clients"]) ==
                            (stage, target, clients) and r["scans"]]
                if not selected:
                    continue
                for variant in sorted({r["variant"] for r in selected}):
                    group = [r for r in selected if r["variant"] == variant]

                    def mid(layer, key, scale=1):
                        values = [r[layer][key] for r in group]
                        return "?" if None in values else f"{median(values)*scale:.2f}"

                    yield (f"{stage} / {target} / {clients}", variant, len(group),
                           f'{median(r["seconds"] for r in group)*1000:.2f}',
                           mid("sql", "history_reads"), mid("sql", "hot_reads"),
                           mid("kernel", "rbytes", 1/2**20), mid("kernel", "workingset_refault_file"),
                           mid("kernel", "stall_us", .001), mid("kernel", "usage_usec", 1e-6))


def report(hosts):
    yield "# 5a | Local paired observations"
    yield ""
    yield "See the [protocol](pressure-study.md) for seed ranges, order and decisions."
    yield "Each effect row uses five pairs in seed order. The first two values are"
    yield "separate medians in the indicated unit. Changes, inclusive quartiles and"
    yield "maximum absolute local A/A changes are percentages. Positive favors the"
    yield "second workload. Classification uses unrounded values. Each panel name"
    yield "specifies the schedule stage, reference state and lookup clients."
    yield ""
    yield "Recovery starts at the last scan finish or second 17 in lookup controls."
    yield "Times and A/A differences are seconds. Extra request-seconds measure"
    yield "exposure latency including queueing. Positive means more waiting."
    yield "A question mark denotes censoring or an unavailable counter."
    yield ""
    yield "Resource medians cover the whole measured interval on the scanning side."
    yield "Settings include their own mixed stock reference. SQL reads count 8 KiB"
    yield "blocks. Linux reads are cgroup MiB, stalls are memory PSI some in ms"
    yield "and CPU includes all container processes. Scan time is per report."
    yield ""
    for i, host in enumerate(hosts, 1):
        e.require(host["state"] == "Finished" and len(host["rows"]) == host["planned"],
                  "incomplete host")
        groups = host["comparisons"]
        yield f'## Series {i} · {host["platform"]}'
        yield ""
        yield from table(["Panel", "Metric", "A, B", "Changes", "Q1, median, Q3", "A/A", "Decision"],
                         effects(groups))
        yield from table(["Panel", "Recovery A", "Recovery B", "A/A", "Decision", "Extra request-s"],
                         delays(groups))
        yield from table(["Panel", "Variant", "n", "Scan ms", "History reads", "Hot reads",
                          "Linux MiB", "File refaults", "Stall ms", "CPU s"], counters(host["rows"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("export", type=Path)
    args = parser.parse_args()
    snapshot = json.loads(args.export.read_bytes())
    e.require(snapshot["version"] == 1, "export version")
    print("\n".join(report(snapshot["pressure"]["hosts"])).rstrip())


if __name__ == "__main__":
    main()
