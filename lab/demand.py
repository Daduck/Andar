"""Evaluate the fixed-width submission intervention on verified read traces."""
from fractions import Fraction
from statistics import median

from . import evidence as e, waits


def interval(member, start, end):
    rows = member["io"][start:end]
    out = waits.interval(member, start, end)
    flags = [f for sample in rows for f in sample["flags"]]
    e.require(len(flags) == out["count"], "incomplete demand data")
    out.update(ahead=sum(row["ahead"] for row in rows),
               immediate=sum(f == 0 for f in flags))
    for bit, field in ((2, "sync"), (4, "aio"), (8, "latch"), (16, "os"), (32, "signal")):
        out[field] = sum(bool(f & bit) for f in flags)
    return out


def evaluate(bins):
    verdict = {}
    for profile in ("stream", "cold"):
        target, control = bins[profile+"-24"], bins[profile+"-128"]
        for name in ("normal", "24", "128"):
            pairs = bins[profile+"-"+name]
            e.require(len(pairs) == 4 and [p["reversed"] for p in pairs] == [False, True]*2,
                      "intervention orders")
        matched = 0
        for p in target:
            a, b = p["normal"], p["other"]
            threshold = 2*a["count"]
            matched += (5*(a["ahead"]-b["ahead"]) >= threshold and
                        5*(b["waits"]-a["waits"]) >= threshold and
                        5*(b["signal"]-a["signal"]) >= threshold and
                        20*b["cpu"] >= 21*a["cpu"])

        def within(key):
            diffs = []
            for p in control:
                a, b = p["normal"], p["other"]
                diffs.append(Fraction(b[key]-a[key], a["cpu" if key == "cpu" else "count"]))
            return abs(10*median(diffs)) < 1

        small = {k: within(k) for k in ("waits", "signal", "cpu")}
        verdict[profile] = dict(matched=matched, within=small, passed=matched >= 3 and all(small.values()))
    return verdict


def summarize(cells, reference, traces):
    refs = {c["width"]: c["buffers"]["16"] for c in reference["cells"]}
    windows = {s: {} for s in ("1-32", "1-8", "9-32")}
    for cell in cells:
        reverse = cell["width"] == 128
        for profile in ("stream", "cold"):
            for pair in cell[profile]:
                for m in pair:
                    size = m["width"]
                    ref = refs[size][profile]
                    ordered = traces[f"worker-{size}-16-{profile}"]
                    e.require(m["profile"] == ref["profile"] and m["exposed"] and
                              len(m["io"]) == len(ordered) == 32 and
                              all(x["sequence"] == y["sequence"] and x["count"] == y["starts"]
                                  for x, y in zip(m["io"], ordered)), "different demand ranges")
                a, b = pair[::-1] if reverse else pair
                step = "normal" if b["mode"] == "n" else str(b["width"])
                e.require(a["mode"] == "n" and ((step == "normal" and (a["width"], b["width"]) == (24, 128))
                          or (b["mode"] == "h" and a["width"] == b["width"])), "demand treatment")
                for start, end in ((0, 32), (0, 8), (8, 32)):
                    x, y = interval(a, start, end), interval(b, start, end)
                    e.require(x["count"] == y["count"] > 0 and min(x["cpu"], y["cpu"]) > 0, "demand baseline")
                    bins = windows[f"{start+1}-{end}"]
                    bins.setdefault(profile+"-"+step, []).append(dict(normal=x, other=y, reversed=reverse))
    return dict(windows=windows, verdict=evaluate(windows["1-32"]))
