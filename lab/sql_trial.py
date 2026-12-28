"""Decode one isolated PostgreSQL 19 observation, including its raw pgbench log."""
import json
from math import ceil
from statistics import median

from .evidence import require

PAGES = {"resident": 1024, "cached": 24576, "pressure": 163840}
PRE, SPAN, POST, STEP = 5, 12, 10, 3
RATE = 2000
SECOND = 1_000_000


def parameters(condition, clients, seed, mode, variant="stock"):
    env = dict(ROWS=7*PAGES[condition], CAP=1024, BUFFERS=128, PARALLEL=0,
               CONCURRENCY=16, OBSERVE=1, PRE=PRE, SPAN=SPAN, POST=POST,
               STEP=STEP, CLIENTS=clients, SEED=seed, RATE=RATE, MODE=mode)
    env.update({"stock": {}, "ram": {"CAP": 2048}, "buffers": {"BUFFERS": 256},
                "parallel": {"PARALLEL": 2}, "serial_io": {"CONCURRENCY": 1}, "light": {"OBSERVE": 0}}[variant])
    return env


def classify(pages, sql, kernel):
    """Classify a repeated probe separately from the mixed measurement."""
    size = 8192*pages
    if sql["history_hits"] >= .95*pages and sql["history_reads"] <= .05*pages:
        return "resident"
    reads = kernel.get("rbytes")
    if sql["history_reads"] < .20*pages or reads is None:
        return "unknown"
    if reads <= .05*size and kernel.get("workingset_refault_file") == 0:
        return "cached"
    if reads >= .25*size and (kernel.get("workingset_refault_file", 0) > 0
                             or kernel.get("stall_us", 0) > 0):
        return "pressure"
    return "unknown"


def delta(one, two):
    return {k: v-one[k] for k, v in two.items() if v is not None and one.get(k) is not None}


def quantile(values, q):
    return values[ceil(q*len(values))-1]


def interval(log, left, right):
    arrivals = [r for r in log if left <= r[0] < right]
    lat = sorted(r[2] for r in arrivals)
    require(lat, "empty lookup interval")
    completed = sum(left <= r[1] < right for r in log)
    return dict(p50=quantile(lat, .50), p95=quantile(lat, .95), p99=quantile(lat, .99),
                p999=quantile(lat, .999), wait99=quantile(sorted(r[3] for r in arrivals), .99),
                lagged=sum(r[3] >= 1000 for r in arrivals), offered=len(lat), done=completed,
                rate=completed/(right-left), latency_sum=sum(lat))


def parse_transactions(lines, origin, clients):
    log = []
    counts = [0]*clients
    for line in lines:
        client, seq, us, script, sec, micro, lag = map(int, line.split())
        require(0 <= client < clients and script == 0 and seq == counts[client]+1
                and 0 <= lag <= us and 0 <= micro < SECOND, "transaction log")
        counts[client] = seq
        end = sec*SECOND + micro - origin
        log.append(((end-us)/SECOND, end/SECOND, us, lag))
    require(all(counts), "missing client")
    return log


def verify_setup(setup, plans, env):
    settings = setup["settings"]
    expected = dict(server_version_num=190000, block_size=8192, shared_buffers=env["BUFFERS"]*128,
                    effective_io_concurrency=env["CONCURRENCY"], listen_addresses="",
                    max_parallel_workers_per_gather=env["PARALLEL"], track_io_timing="on")
    require(all(settings[k] == str(v) for k, v in expected.items()), "effective settings")
    require(setup["check"] == [100000, 35000350000, True, 294], "active fixture")
    require(setup["history"] == 8192*(env["ROWS"]//7) and
            0 < setup["active"] < env["BUFFERS"]*2**20, "relation sizes")
    point = plans["active"]["Plan"]
    report = plans["history"]["Plan"]
    require(point["Node Type"] == "Index Scan" and point["Index Name"] == "active_pkey"
            and point["Actual Rows"] == 1, "lookup plan")
    seq = report["Plans"][0]
    if env["PARALLEL"]:
        require(seq["Node Type"] == "Gather" and seq["Workers Launched"] == env["PARALLEL"],
                "parallel workers")
        seq = seq["Plans"][0]["Plans"][0]
        require(seq["Parallel Aware"] and seq["Actual Loops"] >= env["PARALLEL"], "parallel scan")
    else:
        require(seq["Actual Loops"] == 1, "serial scan")
    loops = seq["Actual Loops"]
    require(report["Node Type"] == "Aggregate" and seq["Node Type"] == "Seq Scan"
            and seq["Relation Name"] == "history" and abs(seq["Actual Rows"]*loops-env["ROWS"]) <= loops/2
            and seq["Shared Hit Blocks"]+seq["Shared Read Blocks"]
            >= env["ROWS"]//7, "report plan")


def parse(raw, env):
    lines = raw.decode("ascii").splitlines()
    require(lines[-1] == "done", "partial trial")
    setup = json.loads(lines[0])
    plans, samples, scans = {}, {}, []
    count = failed = origin = None
    transactions = []
    rows = env["ROWS"]
    q, rem = divmod(rows, 100)
    answer = f"{rows}|{4950*q+rem*(rem+1)//2}|{rows*(rows+1)//2}"
    for i, line in enumerate(lines[1:-1], 1):
        tag, _, data = line.partition(" ")
        if tag == "plan":
            table, body = data.split(" ", 1)
            plans[table] = json.loads(body)[0]
        elif tag == "scan":
            phase, start, end, result = data.split()
            require(answer == result and float(end) > float(start), "scan answer or clock")
            scans.append((phase, float(start), float(end)))
        elif tag == "sample":
            phase, at, counters = data.split(" ", 2)
            require(at not in samples, "duplicate sample")
            samples[at] = dict(phase=phase, sql=json.loads(counters))
        elif tag == "kernel":
            at, counters = data.split(" ", 1)
            k = {key: int(v) for key, v in (x.split("=") for x in counters.split())}
            require(k["oom"] == k["oom_kill"] == k["swap"] == 0, "memory violation")
            samples[at]["kernel"] = k
        elif tag == "origin":
            origin = round(float(data)*SECOND)
        elif line.startswith("number of transactions actually processed:"):
            count = int(line.split()[-1])
        elif line.startswith("number of failed transactions:"):
            failed = int(line.split(":")[1].split()[0])
        elif tag == "transactions":
            transactions = lines[i+1:-1]
            break
        else:
            raise ValueError("unexpected record")
    verify_setup(setup, plans, env)
    require(origin and [x[0] for x in scans[:2]] == ["warm", "verify"], "warmup")
    series = [dict(t=round(float(at)-origin/SECOND, 6), **s) for at, s in samples.items()]
    seconds = PRE+SPAN+POST
    require([s["phase"] for s in series] == ["probe", "warm", "start"] +
            ["tick"]*((seconds-1)*env["OBSERVE"])+["end"], "telemetry gap")
    require(all(0 <= tick["t"]-i < 1 for i, tick in enumerate(series[3:-1], 1)), "late telemetry")
    def changes(start, end):
        return {key: delta(series[start][key], series[end][key]) for key in ("sql", "kernel")}
    probe, observed = changes(0, 1), changes(2, -1)
    condition = classify(rows//7, **probe)
    times = [[round(a-origin/SECOND, 6), round(b-origin/SECOND, 6)] for name, a, b in scans[2:]]
    mode = env["MODE"]
    if mode in ("fixed", "scan"):
        require(len(times) == SPAN//STEP and all(0 <= a-PRE-i*STEP < .25 and b-a < STEP
                for i, (a, b) in enumerate(times)), "scan cadence")
    elif mode == "continuous":
        require(times and times[0][0] < PRE+.25 and times[-1][1] >= PRE+SPAN, "continuous scans")
    else:
        require(mode == "alone" and not times, "unexpected scan")
    result = dict(setup=setup, condition=condition, probe=probe, observed=observed, samples=series[2:],
                  scans=times, scan_seconds=median(b-a for a, b in times) if times else None,
                  scan_bytes=len(times)*setup["history"], failures=failed)
    if mode == "scan":
        require(count is None and not transactions, "lookup during scan control")
        return result
    require(failed == 0 and len(transactions) == count, "failed or missing transactions")
    log = parse_transactions(transactions, origin, env["CLIENTS"])
    require(min(r[0] for r in log) < .25 and max(r[0] for r in log) >= seconds-.25,
            "incomplete lookup stream")
    require(all(any(a <= r[1] < b for r in log) for a, b in times), "missing overlap")
    timeline = [interval(log, i, i+1) for i in range(seconds)]
    last = times[-1][1] if times else PRE+SPAN
    recovery = [interval(log, last+i, last+i+1) for i in range(max(0, int(seconds-last)))]
    result.update(timeline=timeline, recovery=recovery, before=interval(log, 1, PRE),
                  during=interval(log, PRE, PRE+SPAN), after=interval(log, PRE+SPAN, seconds),
                  logged=count, overlap=sum(b-a for a, b in times))
    return result
