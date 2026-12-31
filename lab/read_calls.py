"""Evaluate the registered adjacent-limit comparisons without SQL timings."""
from . import activity, evidence as e


def serial_gate(traces):
    for profile in ("stream", "cold"):
        low, high = (traces[f"worker-{width}-16-{profile}"] for width in (24, 128))
        e.require(len(low) == len(high) == 32, "serial scan count")
        for a, b in zip(low, high):
            e.require(a["starts"] == b["starts"] > 0 and a["sequence"] == b["sequence"],
                      "different serial ranges")
            e.require(all(t["peak"] == 1 and t["overlapping"] == 0 for t in (a, b)),
                      "overlapping serial requests")


def qualify(reference):
    sizes = [8, 16, 24, 128]
    cells = reference["cells"]
    e.require([(c["method"], c["width"]) for c in cells] == [("worker", s) for s in sizes],
              "read reference order")
    for profile in ("stream", "cold"):
        members = [c["buffers"]["16"][profile] for c in cells]
        e.require(all(m["profile"] == members[0]["profile"] for m in members), "different pages")
        hist = [m["histograms"] for m in members]
        counts = [sum(map(sum, rows)) for rows in hist]
        e.require(counts[0] > counts[1] > counts[2] == counts[3] and
                  all(a+[0]*13 == b for a, b in zip(hist[2], hist[3], strict=True)),
                  "unexpected completion mix")


def totals(member):
    # Include first lifetime readings once, then only differences.
    groups = member["groups"]
    workers = [w for g in groups for w in g["workers"]+g["births"]]
    result = dict(worker_count=len(groups[-1]["workers"])+len(groups[-1]["births"]),
                  births=sum(len(g["births"]) for g in groups),
                  throttles=sum(g["throttles"] for g in groups))
    for k in ("cpu_ns", "user_ticks", "kernel_ticks", "calls", "returned", "voluntary", "involuntary"):
        result["backend_"+k] = sum(g["backend"][k] for g in groups)
        result["worker_"+k] = sum(w[k] for w in workers)
    return result


def compare(low, high):
    def reduced(key):
        a, b = [m["backend_"+key]+m["worker_"+key] for m in (low, high)]
        return a > 0 and b*100 <= a*95

    return all(reduced(key) for key in ("calls", "voluntary", "cpu_ns"))


def summarize(cells, reference):
    refs = {c["width"]: c["buffers"]["16"] for c in reference["cells"]}
    bins = {}
    for c, first in zip(cells, (8, 128, 8, 128), strict=True):
        e.require(c["width"] == first and c["method"] == "worker", "read order")
        for profile in ("stream", "cold"):
            for i, pair in zip(range(3), c[profile], strict=True):
                for side, m in zip(range(2), pair, strict=True):
                    size = activity.limit_width(first, i, side, reads=True)
                    e.require(m["width"] == size and m["exposed"] and
                              m["profile"] == refs[size][profile]["profile"], "read profile")
                    if "io" in m:
                        hist = refs[size][profile]["histograms"]
                        e.require(len(hist) == 32 and all(s["count"] == sum(h)
                                  for s, h in zip(m["io"], hist, strict=True)), "stock I/O count")
                a, b = sorted(pair, key=lambda member: member["width"])
                low, high = totals(a), totals(b)
                key = f'{profile}-{a["width"]}-{b["width"]}'
                bins.setdefault(key, []).append(dict(first=pair[0]["width"], low=low, high=high,
                                                     joint=compare(low, high)))
    e.require(len(bins) == 6 and all(len(pairs) == 4 for pairs in bins.values()), "read matrix")
    counts = {k: sum(p["joint"] for p in pairs) for k, pairs in bins.items()}
    supported = all(n <= 1 if k.endswith("-128") else n >= 3 for k, n in counts.items())
    return dict(pairs=bins, joint=counts, supported=supported)
