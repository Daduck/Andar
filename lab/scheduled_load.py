"""Windows scheduled offers and portable offline reconciliation for 7d.4."""
import argparse
import gzip
import json
import os
from pathlib import Path
from statistics import quantiles

from . import evidence as e
from .scheduled import COUNT, DEPTHS, SEEDS, request
from .shadow_load import capture, percentiles


def schedule():
    for d in DEPTHS:
        for policy in ("exact", "check"):
            yield "warm", d, 2, 50, 900, "steady", policy
        for _ in range(2):
            yield "aa", d, 2, 50, 900, "steady", "exact"
        for seed in SEEDS:
            for policy in (("exact", "check") if seed % 2 else ("check", "exact")):
                yield "pair", d, 2, 50, seed, "steady", policy
        for policy in ("fixed", "light"):
            yield "control", d, 2, 50, 901, "steady", policy
        for gap in (200, 10, 2):
            for policy in ("exact", "check"):
                yield "sweep", d, 2, gap, 901, "steady", policy
    for consumers in (1, 4):
        yield "lanes", 16, consumers, 10, 901, "steady", "exact"
    for mode in ("burst", "skew", "slow", "periodic", "stalled"):
        yield "stress", 16, 2, 50, 901, mode, "exact"


def replay(case, text, rss, *, shared=False):
    _, d, lanes, gap, seed, mode, strategy = case
    fixed = strategy == "fixed"
    cap = 32 if fixed else 512
    e.require(cap*8192 <= rss <= 256 << 20 and len(text) < 2 << 20, "budget")
    lines = iter(text.splitlines())

    def row(tag):
        fields = next(lines, "").split()
        e.require(fields and fields[0] == tag and all(
            x.isascii() and x.isdecimal() for x in fields[1:]), "journal")
        return list(map(int, fields[1:]))

    peak, meta, slots = row("pool")
    e.require(0 < peak <= cap and 0 < meta <= 128*cap and 0 < slots <= (524288 if shared else cap*lanes*256))
    workload = [request(i, d, gap, seed, mode) for i in range(COUNT)]
    last_due = workload[-1][1]*1000
    offered, service = [0]*d, [0]*d
    width_offers, width_matches = [0]*16, [0]*16
    cpu, cycles = [0, 0], [0, 0]
    accepted, lag, reserve, busy = {}, [], [], []
    probes = [[0]*4 for _ in range(2)]
    stop = lost = 0
    limit = 60*10**9
    for owner in range(d):
        who, finish, ticks, cost = row("producer")
        e.require(who == owner and 0 < finish < limit and cost > 0)
        cpu[0] += ticks
        cycles[0] += cost
        stop = max(stop, finish)
        prior = 0
        for i, (user, arrival, n) in enumerate(workload):
            if user != owner:
                continue
            idx, due, width, issue, held, sent, ok, used, seen, failed, skipped = row("offer")
            e.require((idx, due, width) == (i, arrival*1000, n), "schedule")
            e.require(max(prior, due) <= issue <= sent <= finish and ok in (0, 1)
                      and used <= peak, "issue")
            prior = sent
            lag.append(issue-due)
            busy.append(used)
            if strategy == "light":
                e.require(held == 0)
            else:
                e.require(issue <= held <= sent)
                reserve.append(held-issue)
            need = 16 if fixed else width
            taken = seen-failed-skipped
            e.require(need <= seen <= cap and (not skipped or strategy == "check"), "probes")
            e.require((taken == need and used >= need) if ok else
                      (0 <= taken < need and seen == cap), "reservation")
            for j, v in enumerate([1, seen, failed, skipped]):
                probes[ok][j] += v
            offered[user] += width
            width_offers[width-1] += 1
            if ok:
                accepted[i] = (issue, sent)
            else:
                lost += width
    end = stop
    before = pending = 0
    transit, queue, scheduled, actual, completed = [], [], [], [], []
    for lane in range(lanes):
        who, ticks, cost = row("consumer")
        e.require(who == lane and cost > 0)
        cpu[1] += ticks
        cycles[1] += cost
        last = 0
        orders = [-1]*d
        for _ in range(sum(i % lanes == lane for i in accepted)):
            i, got, done = row("match")
            e.require(i in accepted and i % lanes == lane, "unowned completion")
            issue, sent = accepted.pop(i)
            owner, arrival, width = workload[i]
            e.require(orders[owner] < i and max(sent, last) <= got <= done < limit, "delivery")
            e.require(mode != "stalled" or got >= stop, "early release")
            orders[owner] = i
            last = done
            end = max(end, done)
            transit.extend(((sent, 1), (got, -1)))
            queue.append(got-sent)
            scheduled.append(done-arrival*1000)
            actual.append(done-issue)
            completed.append(done)
            service[owner] += width
            width_matches[width-1] += 1
            if done <= stop:
                before += width
            else:
                pending += 1
    e.require(not accepted and next(lines, None) is None and completed, "ledger")
    e.require(sum(service)+lost == sum(offered) == 17408 and width_offers == [128]*16
              and sum(width_matches) == probes[1][0], "coverage")
    depth = high = 0
    for _, delta in sorted(transit, key=lambda x: (x[0], -x[1])):
        depth += delta
        high = max(high, depth)
    e.require(depth == 0)
    # Scheduled but unfinished at each cut includes refusals and unissued work.
    cuts = [last_due*i//4 for i in range(1, 5)]
    backlog = [sum(t*1000 <= cut for _, t, _ in workload)-sum(t <= cut for t in completed)
               for cut in cuts]
    lag = percentiles(lag)
    return dict(case=case, rss=rss, pool_metadata=meta, descriptors=slots, offered=offered,
                service=service, width_matches=width_matches, lost=lost, refused=probes[0][0],
                scans=probes, peak=peak, mean=sum(busy)/COUNT, cpu_100ns=cpu, cycles=cycles,
                stop_ns=stop, pending=pending, before_stop=before, drain_ns=end-stop,
                lag_ns=lag, tail_ns=end-last_due, backlog=backlog,
                reserve_ns=percentiles(reserve), queue_peak=high, queue_mean=round(sum(queue)/end, 4),
                queue_ns=percentiles(queue), scheduled_ns=percentiles(scheduled),
                actual_ns=percentiles(actual), pages_s=round(sum(service)*1e9/end, 3),
                during_s=round(before*1e9/stop, 3),
                within=not lost and lag[2] <= 1_000_000 and end-last_due <= 5_000_000)


def study(path, record):
    e.require(not record or os.name == "nt")
    rows = []
    with gzip.open(path, "xt" if record else "rt", encoding="ascii") as journal:
        for case in schedule():
            if record:
                text, rss = capture(case, "scheduled")
                journal.write(e.encode([case, text, rss])+"\n")
                journal.flush()
                e.require(path.stat().st_size < 256 << 20)
            else:
                identity, text, rss = json.loads(journal.readline(3 << 20))
                e.require(list(case) == identity)
            rows.append(replay(case, text, rss))
        if not record:
            e.require(not journal.read(1))
    return rows


def decision(rows):
    """Only runs from a complete replay can qualify the declared synthetic workload."""
    e.require([tuple(r["case"]) for r in rows] == list(schedule()), "schedule")
    return paired(rows, "check", "exact", len(SEEDS))


def paired(rows, policy, target, repeats, *, baseline="exact"):
    result = []
    for depth in DEPTHS:
        def group(kind, policy):
            cells = [r for r in rows if r["case"][0] == kind and r["case"][1] == depth
                     and r["case"][-1] == policy]
            return sorted(cells, key=lambda r: r["case"][4])

        aa = group("aa", baseline)
        reference = group("pair", baseline)
        candidate = group("pair", policy)
        scored = group("pair", target)
        e.require(len(aa) == 2 and len(reference) == len(candidate) == len(scored) == repeats)
        valid = all(r["within"] for r in aa+reference+candidate)
        metrics = {}
        for key in ("pages_s", "scheduled_ns"):
            def value(r):
                return r[key] if key == "pages_s" else r[key][2]

            def improvement(a, b):
                return (value(b)/value(a)-1)*(100 if key == "pages_s" else -100)

            drift = improvement(*aa)
            deltas = [improvement(a, b) for a, b in zip(reference, candidate)]
            q = quantiles(deltas, n=4, method="inclusive")
            verdict = "inconclusive"
            if valid and abs(drift) <= 5:
                if q[0] > 5:
                    verdict = "improvement"
                elif q[-1] < -5:
                    verdict = "regression"
            metrics[key] = dict(drift=drift, pairs=deltas, quartiles=q, verdict=verdict)
        # A noisy tail disqualifies the comparison even if the rate is stable.
        if any(abs(m["drift"]) > 5 for m in metrics.values()):
            for m in metrics.values():
                m["verdict"] = "inconclusive"
        result.append(dict(depth=depth, passed=sum(r["within"] for r in scored),
                           offered=sum(sum(r["offered"]) for r in scored),
                           matched=sum(sum(r["service"]) for r in scored), metrics=metrics))
    return dict(normal=all(row["passed"] == repeats for row in result), results=result)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("journal", type=Path)
    cli.add_argument("--capture", action="store_true")
    cli.add_argument("--decision", action="store_true", help="normal synthetic coverage and paired costs")
    args = cli.parse_args()
    report = study(args.journal, args.capture)
    print(e.encode(decision(report) if args.decision else report))
