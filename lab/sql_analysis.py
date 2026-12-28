"""Descriptive, within-worker SQL comparisons. No score can dispatch work."""
from collections import defaultdict
from statistics import median, quantiles

from . import evidence as e


def effect(left, right, higher=False):
    if left is None or right is None or left <= 0:
        return None
    return (right-left)*100/left if higher else (left-right)*100/left


def summarize(left, right, tolerance, threshold, higher=False):
    changes = [effect(a, b, higher) for a, b in zip(left, right)]
    result = dict(left=median(left), right=median(right), changes=changes, tolerance=tolerance,
                  median=None, low=None, high=None, outcome="inconclusive", material=False)
    if len(changes) != 5 or None in changes:
        return result
    low, middle, high = quantiles(changes, n=4, method="inclusive")
    result.update(median=middle, low=low, high=high)
    if tolerance is None or tolerance > threshold:
        return result
    if low > tolerance:
        outcome = "improved"
    elif high < -tolerance:
        outcome = "regressed"
    elif low >= -tolerance and high <= tolerance:
        outcome = "unchanged"
    else:
        return result
    result.update(outcome=outcome, material=outcome != "unchanged" and abs(middle) >= threshold)
    return result


def recovery(obs, latency_noise, rate_noise):
    baseline = obs["before"]
    consecutive = 0
    for i, step in enumerate(obs["recovery"]):
        if (step["p99"] <= baseline["p99"]*(1+max(10, latency_noise)/100) and
                step["rate"] >= baseline["rate"]*(1-max(5, rate_noise)/100)):
            consecutive += 1
            if consecutive == 3:
                return i-2
        else:
            consecutive = 0
    return None


def analyze(group, control):
    def values(pairs, metric):
        return [[obs["during"][metric] if metric != "scan_seconds" else obs[metric]
                 for obs in side] for side in zip(*pairs)]

    result = {}
    for key, threshold in (("p99", 10), ("rate", 5), ("scan_seconds", 10)):
        a, b = values(control, key)
        left, right = values(group, key)
        if None in a+b+left+right:
            continue
        band = max(abs(effect(x, y)) for x, y in zip(a, b))
        result[key] = summarize(left, right, band, threshold, key == "rate")

    def delays(pairs):
        return [[recovery(obs, result["p99"]["tolerance"], result["rate"]["tolerance"])
                 for obs in side] for side in zip(*pairs)]

    a, b = delays(control)
    left, right = delays(group)
    wait = dict(left=left, right=right, tolerance=None, median=None, outcome="censored")
    if None not in a+b+left+right:
        band = max(abs(x-y) for x, y in zip(a, b))
        diff = [y-x for x, y in zip(left, right)]
        low, middle, high = quantiles(diff, n=4, method="inclusive")
        verdict = "inconclusive"
        if low > band and middle >= 2+band:
            verdict = "prolonged"
        elif high < -band and middle <= -2-band:
            verdict = "shorter"
        elif max(abs(low), abs(high)) <= band:
            verdict = "within noise"
        wait.update(tolerance=band, median=middle, low=low, high=high, outcome=verdict)
    result["recovery"] = wait
    extra = []
    for old, new in group:
        l, r = old["during"], new["during"]
        extra.append((r["latency_sum"]/r["offered"]*l["offered"]-l["latency_sum"])/1e6)
    result["extra_seconds"] = extra
    return result


def comparisons(accepted):
    panels = defaultdict(dict)
    for task, obs in accepted:
        key = (task["stage"], task["condition"], task["clients"])
        cell = panels[key]
        item = task["pair"], task["side"]
        e.require(item not in cell, "duplicate member")
        cell[item] = obs
    groups = {key: [(cell[i, 0], cell[i, 1]) for i in range(5)]
              for key, cell in panels.items() if len(cell) == 10}
    rows = []
    for (stage, condition, clients), group in groups.items():
        if stage in ("noise", "mixed-noise"):
            continue
        calibration = "noise" if stage in ("primary", "confirm", "continuous", "load") else "mixed-noise"
        control = groups[(calibration, condition, clients)]
        rows.append(dict(stage=stage, condition=condition, clients=clients, **analyze(group, control)))
    return rows
