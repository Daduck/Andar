"""Evaluate the frozen virtual workloads, with no machine timing in a verdict."""
from collections import Counter
from dataclasses import asdict
from statistics import median, quantiles

from . import evidence as e, object_model as model
from .object_model import END, SECOND, START, STOP

SEEDS = range(51001, 51006)


def p99(values, minimum=200):
    if len(values) < minimum:
        return None
    return sorted(values)[len(values)-1-len(values)//100]


def interval(entries, start, stop, minimum=200):
    arrivals = [a for a in entries if start <= a.arrival < stop]
    latencies = [a.finish-a.arrival for a in arrivals if a.ok]
    done = sum(a.ok and start <= a.finish < stop for a in entries)
    return dict(offered=len(arrivals), samples=len(latencies), p99=p99(latencies, minimum),
                done=done, rate=done*SECOND/(stop-start), misses=sum(not a.hit for a in arrivals),
                rereads=sum(a.reread for a in arrivals), failed=len(arrivals)-len(latencies))


def windows(entries, origin):
    n = max(0, (END-origin)//SECOND)
    bins, done = [[] for _ in range(n)], [0]*n
    for a in entries:
        i = (a.arrival-origin)//SECOND
        j = (a.finish-origin)//SECOND
        if a.ok and 0 <= i < n:
            bins[i].append(a.finish-a.arrival)
        if a.ok and 0 <= j < n:
            done[j] += 1
    return [(p99(lat, 100), count) for lat, count in zip(bins, done)]


def recovery(entries, control, finish):
    if finish is None:
        return "failed"
    if finish+3*SECOND > END:
        return "censored"
    if len(entries) < 300:
        return "sparse"
    seen = good = 0
    for i, ((t, count), (ref, base)) in enumerate(zip(windows(entries, finish), windows(control, finish))):
        if t is None or ref is None or not base:
            good = 0
            continue
        seen += 1
        good = good+1 if 100*t <= 105*ref and 100*count >= 95*base else 0
        if good == 3:
            return i-2
    return "censored" if seen >= 3 else "sparse"


def by_db(entries, count):
    groups = [[] for _ in range(count)]
    for a in entries:
        groups[a.db].append(a)
    return groups


def metrics(sim, reference):
    entries, scans = sim.answers
    groups = by_db(entries, sim.p.databases)
    base, controls = reference
    scan_ok = sum(a.ok for a in scans)
    last = max((a.finish for a in scans), default=STOP) if scan_ok == len(scans) else None

    def service(current, alone):
        return dict(interval(current, START, STOP),
                    recovery=recovery(current, alone, last) if scans else None,
                    completed=sum(a.ok for a in current), total=len(current))

    tenants = [service(group, ref) for group, ref in zip(groups, controls)]
    active = service(entries, base)
    for k in ("offered", "done", "misses", "rereads", "samples", "failed", "completed", "total"):
        e.require(sum(t[k] for t in tenants) == active[k], "tenant reconciliation")
    complete = active["completed"] == len(entries) and scan_ok == len(scans)
    cost = model.price(sim.gets, sim.transferred)
    return dict(arm=sim.arm.name, gets=sim.gets, bytes=sim.transferred, useful=sim.useful,
                retries=sim.retries, faults=sim.faults, failed_pages=sim.failed_pages,
                followers=sim.followers, queue_us=sim.queue_us, link_wait_us=sim.link_wait_us,
                cost=cost, cheap=model.price(sim.gets, sim.transferred, 100),
                dear=model.price(sim.gets, sim.transferred, 10000),
                per_mib=cost*model.MIB/sim.useful if sim.useful else None, complete=complete,
                scan_done=scan_ok, scan_total=len(scans), scan_p99=p99([a.finish-a.arrival for a in scans if a.ok]),
                scan_us=last-START if scans and last else None, active=active, tenants=tenants,
                before=interval(entries, 10*SECOND, START), after=interval(entries, STOP, END))


def trial(profile, seed, check=False):
    points = list(model.lookups(profile, seed))
    scans = list(model.report(profile, seed))
    e.require(len(points) == 43000 and len(scans) == 4096, "offer")
    expected = Counter((at, key[0]) for at, key in points)
    report = Counter((at, key[0]) for at, key in scans)

    def simulate(arm):
        sim = model.Model(profile, seed, arm).run(points, scans if arm.pages else ())
        a, b = sim.answers
        e.require(Counter((r.arrival, r.db) for r in a) == expected, "lookup coverage")
        e.require(Counter((r.arrival, r.db) for r in b) == (report if arm.pages else {}), "scan coverage")
        e.require(all(r.finish >= r.arrival for r in a+b), "time reversal")
        return sim

    if check:
        one = simulate(model.POINT)
        two = simulate(model.POINT)
        e.require(one.answers == two.answers and one.gets == two.gets and
                  one.transferred == two.transferred and one.faults == two.faults, "A/A")
    alone = simulate(model.ALONE)
    reference = alone.answers[0], by_db(alone.answers[0], profile.databases)
    outcomes = {"alone": metrics(alone, reference)}
    arms = model.arms(profile)[1:]
    for arm in (arms if seed % 2 else reversed(arms)):
        outcomes[arm.name] = metrics(simulate(arm), reference)
    return dict(profile=asdict(profile), seed=seed, slots=profile.slots, aa=check,
                input=e.digest([points, scans]), outcomes=outcomes)


def change(a, b, higher=False):
    if a is None or b is None or a == 0:
        return None
    return 100*((b-a) if higher else (a-b))/a


def worst(left, right, key):
    values = []
    for db, (a, b) in enumerate(zip(left["tenants"], right["tenants"])):
        if not a["offered"]:
            continue
        value = change(a[key], b[key], key == "rate")
        if value is not None:
            values.append((value, db))
    return min(values) if values else (None, None)


def effect(left, right, profile, seed):
    p, db = worst(left, right, "p99")
    rate, owner = worst(left, right, "rate")
    sparse = sum(a["offered"] > 0 and (a["p99"] is None or b["p99"] is None or a["rate"] == 0)
                 for a, b in zip(left["tenants"], right["tenants"]))
    result = {k: change(left[k], right[k]) for k in ("cost", "cheap", "dear", "gets", "bytes")}
    for name, role in (("tiny", 0), ("wake", 4)):
        i = model.tenant(profile, seed, role)
        result[name] = change(left["tenants"][i]["p99"], right["tenants"][i]["p99"])
    return dict(result, worst=p, db=db, rate=rate, owner=owner, sparse=sparse,
                p99=change(left["active"]["p99"], right["active"]["p99"]),
                throughput=change(left["active"]["rate"], right["active"]["rate"], True),
                complete=left["complete"] and right["complete"],
                timely=all(r["scan_total"] == 0 or r["scan_us"] is not None and r["scan_us"] <= 12*SECOND
                           for r in (left, right)))


def spread(values):
    if len(values) != 5 or None in values:
        return [None]*3
    return quantiles(values, n=4, method="inclusive")


def comparison(rows, arm, base):
    effects = [effect(t["outcomes"][base], t["outcomes"][arm], model.Profile(**t["profile"]), t["seed"])
               for t in rows]
    bands = {k: spread([r[k] for r in effects]) for k in
             ("cost", "cheap", "dear", "gets", "bytes", "worst", "rate", "p99", "throughput", "tiny", "wake")}
    reasons = []
    if not all(r["complete"] for r in effects):
        reasons.append("incomplete")
    if not all(r["timely"] for r in effects):
        reasons.append("report limit")
    if any(r["sparse"] or r["worst"] is None or r["rate"] is None for r in effects):
        reasons.append("unresolved")
    if any(r[k] is not None and r[k] < -5 for r in effects for k in ("worst", "rate")):
        reasons.append("service loss")
    if base != "alone":
        if any(r["bytes"] is None or r["bytes"] < 0 for r in effects):
            reasons.append("extra bytes")
        if bands["cost"][0] is None or bands["cost"][0] <= 0 or bands["cost"][1] < 20:
            reasons.append("cost target")
    return dict(arm=arm, base=base, reasons=reasons, bands=bands, pairs=effects)


def summarize(rows):
    e.require([t["seed"] for t in rows] == list(SEEDS) and rows[0]["aa"], "incomplete panel")
    profile = model.Profile(**rows[0]["profile"])
    e.require(all(t["profile"] == asdict(profile) for t in rows), "profile mismatch")
    stats = []
    for arm in model.arms(profile):
        name = arm.name
        obs = [t["outcomes"][name] for t in rows]
        fields = ("gets", "bytes", "useful", "retries", "cost", "per_mib", "scan_us", "scan_done",
                  "queue_us", "link_wait_us", "failed_pages")
        item = {k: median(r[k] for r in obs) if all(r[k] is not None for r in obs) else None for k in fields}
        item.update(arm=name, complete=sum(r["complete"] for r in obs),
                    rate=median(r["active"]["rate"] for r in obs),
                    p99=median(r["active"]["p99"] for r in obs),
                    recovery=[r["active"]["recovery"] for r in obs])
        if name != "alone":
            item["interference"] = comparison(rows, name, "alone")
        if name not in ("alone", "point"):
            item["paired"] = comparison(rows, name, "point")
        stats.append(item)
    return stats
