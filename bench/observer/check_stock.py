"""Recompute the guest control directly from PostgreSQL JSON, without lab imports."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import re
import tarfile


def require(condition, label):
    if not condition:
        raise ValueError(label)


def scans(raw, *, timed=True, io=None):
    # psql emits adjacent arrays, then one integer. Preserve exact decimal times.
    text = raw.decode("ascii").strip()
    decoder = json.JSONDecoder(parse_float=Decimal)
    docs = []
    while text.startswith("["):
        doc, end = decoder.raw_decode(text)
        row, = doc
        docs.append(row)
        text = text[end:].lstrip()
    require(len(docs) == 34 and text == "3500003500000", "scan count or sum")
    require("Execution Time" not in docs[0], "expected plan")
    times, reads = [], []
    for row in docs[1:]:
        plan = row["Plan"]
        node, = plan["Plans"]
        require(node["Node Type"] == "Seq Scan" and node["Relation Name"] == "fixture"
                and node["Actual Rows"] == 1_000_000 and node["Actual Loops"] == 1, "work")
        n, hits = plan["Shared Read Blocks"], plan["Shared Hit Blocks"]
        require(type(n) is type(hits) is int and min(n, hits) >= 0 and n+hits == 4425, "pages")
        require(("Execution Time" in row) == timed, "timing mode")
        if io is not None:
            count, waits = node["I/O Count"], node["I/O Waits"]
            peak, capacity = node["Max Prefetch Distance"], node["Prefetch Capacity"]
            size, distance = node["Average I/O Size"], node["Average Prefetch Distance"]
            active = node["Average I/Os In Progress"]
            require(all(type(v) is int for v in (count, waits, peak, capacity)) and
                    0 < count <= n and 0 <= waits <= count and 0 <= peak <= capacity and
                    all(type(v) in (Decimal, int) for v in (active, size, distance)) and
                    active == 1 and 0 <= distance <= peak and abs(size*count-n)*2000 <= count,
                    "I/O statistics")
            io.append(dict(count=count, waits=waits, distance=round(distance*1000),
                           peak=peak, capacity=capacity))
        if timed:
            us = row["Execution Time"]*1000
            require(us == int(us) and us > 0, "microseconds")
            times.append(int(us))
        reads.append(n)
    return times[1:], reads[1:]  # Exclude exactly one warmup, regardless of cost.


def drift(left, right):
    """Descriptive only. Never split the 32-scan sum for qualification."""
    delta = [b-a for a, b in zip(left, right, strict=True)]
    total = sum(delta)
    return dict(same_direction=sum(n*total > 0 for n in delta),
                groups=[round(100*sum(delta[i:i+8])/sum(left[i:i+8]), 2) for i in range(0, 32, 8)])


def compare(raw, target, floor):
    times, profiles = zip(*(scans(data) for data in raw), strict=True)
    left, right = map(sum, times)
    matched = sum(profiles[0]) == sum(profiles[1])
    return dict(us=[left, right], profiles=list(profiles), matched=matched, drift=drift(*times),
                stable=matched and 20*abs(right-left) <= left,
                exposed=[min(seq) >= floor for seq in profiles],
                same_scans=all(seq == target for seq in profiles))


def counters(raw, *, modes=False, reads=False):
    groups, tasks = [], []
    for data in raw:
        head, *rows, tail = data.decode("ascii").splitlines()
        require(data.endswith(b"\n") and tail == "complete", "snapshot")
        kind, *nums = head.split()
        require(kind == "group" and len(nums) == 4 and all(s.isdigit() for s in nums), "group")
        groups.append(list(map(int, nums)))
        table = {}
        for line in rows:
            role, *nums = line.split()
            require(role in ("backend", "worker") and all(s.isdigit() for s in nums), "role")
            require(len(nums) == (12 if reads else 8 if modes else 6), "task fields")
            pid, parent, start, *stats = map(int, nums)
            require(min(pid, parent, start) > 0 and pid != parent, "identity")
            table[role, pid, parent, start] = stats
        require(len({k[1] for k in table}) == len(rows) and len({k[2] for k in table}) == 1,
                "process set")
        tasks.append(table)
    return groups, tasks


def schedule(raw, method, *, rejected=False):
    """Recount both snapshots by task identity, without the lab decoder."""
    groups, tasks = counters(raw)
    a, b = tasks
    extra = set(b)-set(a)
    if extra:
        require(rejected and method == "worker" and len(b) <= 9 and
                all(k[0] == "worker" for k in extra), "unexpected worker")
    require(not set(a)-set(b), "process replacement")
    group = [y-x for x, y in zip(*groups, strict=True)]
    require(min(group) >= 0 and min(group[:2]) > 0, "group delta")
    backends, workers = [], []
    for key in a:
        cpu, wait, slices = (y-x for x, y in zip(a[key], b[key], strict=True))
        require(min(cpu, wait, slices) >= 0, "task delta")
        dest = workers if key[0] == "worker" else backends
        dest.append(dict(cpu_ns=cpu, queue_ns=wait, slices=slices))
    backend, = backends
    require(backend["cpu_ns"] and backend["slices"], "empty backend")
    require((method == "worker" and 2 <= len(workers) <= 8 and sum(w["cpu_ns"] for w in workers))
            or (method == "sync" and not workers), "worker count")
    row = dict(elapsed_cs=group[0], group_us=group[1], throttles=group[2], throttled_us=group[3],
               backend=backend, workers=workers)
    if extra:
        row.update(workers=None, worker_counts=[len(workers), len(workers)+len(extra)])
    return row


def scheduling_counts(pairs):
    blocks = [b for p in pairs for b in p["blocks"]]
    live = sum(b["backend"]["queue_ns"] for b in blocks) > 0
    failed = cpu = wait = 0
    for p in pairs:
        x, y = p["us"]
        if abs(x-y)*20 <= x:
            continue
        failed += 1
        first, second = (b["backend"] for b in p["blocks"])
        sign = 1 if y > x else -1
        cpu += sign*(second["cpu_ns"]-first["cpu_ns"])*2 >= abs(x-y)*1000
        wait += sign*(second["queue_ns"]-first["queue_ns"])*2 >= abs(x-y)*1000
    result = dict(blocks=len(blocks), failures=failed, queue_live=live, cpu_half=cpu,
                  queue_half=wait if live else None, throttled_blocks=sum(b["throttles"] != 0 for b in blocks))
    incomplete = [b for b in blocks if "worker_counts" in b]
    if incomplete:
        result["incomplete_workers"] = len(incomplete)
    return result


def masks(raw, placement):
    def strip(match):
        expected = b"0-3" if placement == "free" else {b"backend": b"2", b"worker": b"3"}[match[2]]
        require(match[3] == expected, "affinity")
        return match[1]

    lines = re.findall(rb"^verify .*?$", raw, re.M)
    clean, n = re.subn(rb"^(verify (backend|worker) \d+ \d+ \d+) ([\d,-]+)$", strip, raw, flags=re.M)
    require(n == len(lines) > 0, "missing affinity")
    return clean


def recount(raw, method, times, *, modes=False, diagnose_ties=False, fenced=False, reads=False, resident=False):
    """Rebuild worker histories by full process identity, including first sightings."""
    data, close, release = [], [], []
    require(len(times) in (0, 32), "group scan count")
    for edge, shot in zip(range(0, 33, 8), raw, strict=True):
        body, sep, suffix = shot.partition(b"complete\n")
        if fenced:
            *census, marker = suffix.splitlines(keepends=True)
            tasks = [b"verify "+b" ".join(line.split()[:4])+b"\n"
                     for line in body.splitlines()[1:]]
            require(sorted(census) == sorted(tasks), "changed census")
            suffix, _, end = marker.rpartition(b" ")
            require(end.endswith(b"\n") and end[:-1].isdigit(), "release")
            suffix += b"\n"
            release.append(int(end))
        key, n, hz, tick = suffix.split()
        require(key == b"boundary" and n == str(edge).encode() and hz == b"100"
                and tick.isdigit() and suffix.endswith(b"\n"), "boundary clock")
        data.append(body+sep)
        close.append(int(tick))
        if fenced:
            require(release[-1] > close[-1], "early release")
        else:
            release.append(close[-1])
    require(not reads or (modes and fenced), "unfenced reads")
    totals, history = counters(data, modes=modes, reads=reads)
    identities = {}
    result = []
    for i, current in enumerate(history):
        require(sum(k[0] == "backend" for k in current) == 1 and
                ((method == "worker" and 3 <= len(current) <= 9) or
                 (method == "sync" and len(current) == 1)), "worker set")
        now = totals[i][0]
        require(max(k[3] for k in current) <= now <= close[i], "birth or close time")
        if not i:
            continue
        previous = history[i-1]
        require(set(previous) <= set(current) and release[i-1] < now, "lost identity")
        delta = [v-u for u, v in zip(totals[i-1], totals[i], strict=True)]
        require(min(delta) >= 0 and delta[1] > 0, "group regression")
        row = dict(first=i*8-7, elapsed_cs=delta[0], group_us=delta[1], throttles=delta[2],
                   throttled_us=delta[3], workers=[], births=[])
        for key in sorted(current, key=lambda k: k[1]):
            stats = current[key]
            if key in previous:
                stats = [v-u for u, v in zip(previous[key], stats, strict=True)]
            require(min(stats) >= 0, "counter regression")
            names = ("cpu_ns", "queue_ns", "slices")
            if modes:
                names += ("user_ticks", "kernel_ticks")
            if reads:
                names += ("calls", "returned", "voluntary", "involuntary")
            value = dict(zip(names, stats, strict=True))
            if key[0] == "backend":
                require(stats[0] and stats[2], "empty backend")
                row["backend"] = value
            else:
                if key not in identities:
                    identities[key] = len(identities)+1
                value["id"] = identities[key]
                if key in previous:
                    row["workers"].append(value)
                else:
                    if modes and diagnose_ties and not fenced and key[3] == close[i-1]:
                        value["start_cs"] = None
                    else:
                        require(key[3] > close[i-1], "birth before sampling")
                        value["start_cs"] = key[3]-totals[i-1][0]
                    row["births"].append(value)
        if times:
            row["us"] = sum(times[i*8-8:i*8])
            require(row["us"] <= (delta[0]+1)*10000, "short interval")
        result.append(row)
    if method == "worker" and not resident:
        require(any(w["cpu_ns"] for r in result for w in r["workers"]+r["births"]), "idle workers")
    if modes:
        # Use the first and last samples directly, independently of the segment sums.
        backend, = [k for k in history[0] if k[0] == "backend"]
        cpu, _, _, user, kernel, *_ = (b-a for a, b in zip(history[0][backend], history[-1][backend]))
        endpoints = dict(cpu_ns=cpu, user_ticks=user, kernel_ticks=kernel)
        for item in [endpoints, *(g["backend"] for g in result)]:
            require(abs(item["cpu_ns"]-10**7*(item["user_ticks"]+item["kernel_ticks"])) <= 20*10**6,
                    "CPU residual")
        return result, endpoints
    return result


def group_counts(pairs):
    failures = first = births = changed = overlap = 0
    for row in pairs:
        x, y = row["us"]
        a, b = row["segments"]
        new = sum(len(r["births"]) for r in a+b)
        births += new
        changed += new > 0
        if 20*abs(x-y) > x:
            failures += 1
            overlap += new > 0
            gap = (a[0]["us"]-b[0]["us"])*(1 if x > y else -1)
            first += 2*gap >= abs(x-y)
    return dict(failures=failures, first_half=first, majority=first > failures//2,
                births=births, pairs_with_births=changed, failures_with_births=overlap)


def cpu_counts(rows):
    cells = {}
    votes = 0
    for row in rows:
        name = f'{row["method"]}-{row["width"]}'
        cell = cells.setdefault(name, dict(user_ticks=0, kernel_ticks=0, max_residual_ns=0,
                                          failures=dict(user=0, kernel=0, unresolved=0)))
        for endpoints, segments in zip(row["cpu"], row["segments"], strict=True):
            for key in ("user_ticks", "kernel_ticks"):
                cell[key] += endpoints[key]
            for item in [endpoints, *(r["backend"] for r in segments)]:
                residual = abs(item["cpu_ns"]-10**7*(item["user_ticks"]+item["kernel_ticks"]))
                cell["max_residual_ns"] = max(cell["max_residual_ns"], residual)
        a, b = row["us"]
        if 20*abs(b-a) <= a:
            continue
        x, y = row["cpu"]
        sign = 1 if b > a else -1
        user_ms = sign*(y["user_ticks"]-x["user_ticks"])*10
        kernel_ms = sign*(y["kernel_ticks"]-x["kernel_ticks"])*10
        leader = "unresolved"
        if sign*(y["cpu_ns"]-x["cpu_ns"]) > 20000000:
            if kernel_ms > user_ms+40:
                leader = "kernel"
            elif user_ms > kernel_ms+40:
                leader = "user"
        cell["failures"][leader] += 1
        if row["method"] == "sync":
            votes += 1 if leader == "user" else -1
    return dict(cells=cells, sync_user_majority=votes > 0)


def journal(directory):
    path = directory/"output"
    receipt = json.loads((directory/"receipt.json").read_bytes())
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024**2), b""):
            digest.update(block)
    require(digest.hexdigest() == receipt["sha256"], "journal")
    return path


def check_untimed(root, report, request, reference):
    encoded = json.dumps(report, sort_keys=True, separators=(",", ":")).encode()
    require(hashlib.sha256(encoded).hexdigest() == request["group_report"] and report["same_scans"],
            "group reference")
    meta = json.loads((root/"request.json").read_bytes())
    split = request["stage"] == "split-stock"
    modes = split or request["stage"] == "cpu-stock"
    stage = request["stage"].removesuffix("-stock")+"-check"
    require(meta["stage"] == stage and all(meta[k] == request[k]
            for k in ("candidate", "build", "width_report")), "untimed identity")
    for cell, ref in zip(report["cells"], reference["cells"], strict=True):
        method, width = ref["method"], ref["width"]
        require((cell["method"], cell["width"]) == (method, width), "untimed order")
        path = journal(root/f"{method}-{width}")
        with tarfile.open(path, "r:") as archive:
            names = archive.getnames()
            require(len(set(names)) == len(names) and archive.extractfile("stage").read() ==
                    (stage+"\n").encode(), "untimed stage")
            for profile in ("stream", "cold"):
                label = profile+"-0-0"
                times, reads = scans(archive.extractfile(label+".sql").read(), timed=False)
                require(reads == cell[profile]["profile"] == ref["buffers"]["16"][profile]["profile"],
                        "untimed scan profile")
                shots = [archive.extractfile(f"{label}.at{n}").read() for n in range(0, 33, 8)]
                if split:
                    shots = [masks(s, "split") for s in shots]
                actual = recount(shots, method, times, modes=modes, fenced=split, reads=split)
                expected = cell[profile]["groups"]
                if modes:
                    expected = expected, cell[profile]["cpu"]
                require(actual == expected, "untimed counters")


def check(root, report, reference, *, details=False, group_root=None, group_report=None):
    request = json.loads((root/"request.json").read_bytes())
    rejected = report.get("rejected") == "worker growth"
    tied = report.get("rejected") == "ambiguous worker birth" and request["stage"] == "cpu-stock"
    require("rejected" not in report or tied or
            (rejected and request["stage"] == "scheduler"), "rejection")
    encoded = json.dumps(reference, sort_keys=True, separators=(",", ":")).encode()
    require(request["stage"] in ("million-stock", "guarded-stock", "scheduler", "group-stock", "cpu-stock", "split-stock")
            and reference["eligible_mib"] == [16]
            and request["width_report"] == hashlib.sha256(encoded).hexdigest(), "reference")
    order = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    split = request["stage"] == "split-stock"
    modes = split or request["stage"] == "cpu-stock"
    grouped = request["stage"] == "group-stock" or modes
    require(grouped == (group_root is not None) == (group_report is not None), "group inputs")
    if grouped:
        check_untimed(group_root, group_report, request, reference)
    pairs = []
    for (method, width), cell, source in zip(order, report["cells"], reference["cells"], strict=True):
        require(all((c["method"], c["width"]) == (method, width) for c in (cell, source)), "order")
        path = journal(root/f"{method}-{width}")
        with tarfile.open(path, "r:") as archive:
            names = archive.getnames()
            require(len(set(names)) == len(names), "duplicate record")
            require(archive.extractfile("stage").read() == (request["stage"]+"\n").encode(), "stage")
            for profile, floor in [("stream", 3319), ("cold", 4425)]:
                target = source["buffers"]["16"][profile]["profile"]
                for i, pair in zip(range(3), cell[profile], strict=True):
                    raw = [archive.extractfile(f"{profile}-{i}-{j}.sql").read() for j in (0, 1)]
                    row = compare(raw, target, floor)
                    if request["stage"] == "scheduler":
                        row["blocks"] = []
                    if grouped:
                        row["segments"] = []
                    for j, member in zip(range(2), pair["members"], strict=True):
                        if grouped:
                            shots = [archive.extractfile(f"{profile}-{i}-{j}.at{n}").read()
                                     for n in range(0, 33, 8)]
                            if split:
                                shots = [masks(s, "split") for s in shots]
                            segments = recount(shots, method, scans(raw[j])[0], modes=modes,
                                               diagnose_ties=tied, fenced=split, reads=split)
                            if modes:
                                segments, endpoints = segments
                                require(endpoints == member["cpu"], "CPU endpoints")
                                row.setdefault("cpu", []).append(endpoints)
                            require(segments == member["groups"], "group counters")
                            row["segments"].append(segments)
                        if "blocks" in row:
                            shots = [archive.extractfile(f"{profile}-{i}-{j}.{s}").read()
                                     for s in ("before", "after")]
                            block = schedule(shots, method, rejected=rejected)
                            require(block == member["scheduler"] and
                                    (block["elapsed_cs"]+1)*10000 >= row["us"][j], "counter mismatch")
                            row["blocks"].append(block)
                        seq = row["profiles"][j]
                        require((member["us"], member["profile"], member["reads"], member["hits"],
                                 member["exposed"]) == (row["us"][j], seq, sum(seq),
                                                        32*4425-sum(seq), row["exposed"][j]), "member")
                    a, b = row["us"]
                    require(pair["noise"] == 100*abs(b-a)/a and
                            all(pair[k] == row[k] for k in ("matched", "stable", "same_scans")), "pair")
                    pairs.append(dict(row, method=method, width=width, profile=profile, pair=i+1))
    verdict = dict(stable=all(p["stable"] for p in pairs),
                   same_scans=all(p["same_scans"] for p in pairs),
                   exposed=all(all(p["exposed"]) for p in pairs))
    verdict["passed"] = not (rejected or tied) and all(verdict.values())
    require(all(report[k] == v for k, v in verdict.items()), "verdict")
    result = dict(verdict, pairs=len(pairs), scans=len(pairs)*64, unstable=sum(not p["stable"] for p in pairs))
    if grouped:
        result["groups"] = group_counts(pairs)
        require(result["groups"] == report["groups"], "first eight verdict")
    if modes:
        count = sum(w["start_cs"] is None for p in pairs for run in p["segments"]
                    for g in run for w in g["births"])
        require(bool(count) == tied and count == report.get("boundary_ties", 0), "worker ties")
        if tied:
            result.update(rejected="ambiguous worker birth", boundary_ties=count)
        result["cpu"] = cpu_counts(pairs)
        require(result["cpu"] == report["cpu"], "CPU verdict")
    if request["stage"] == "scheduler":
        result["diagnostic"] = scheduling_counts(pairs)
        require(result["diagnostic"] == report["diagnostic"], "scheduling verdict")
        require(("incomplete_workers" in result["diagnostic"]) == rejected, "worker coverage")
        if rejected:
            result["rejected"] = report["rejected"]
    if details:
        result["details"] = [{k: v for k, v in p.items() if k != "profiles"} for p in pairs]
    return result


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("report", type=Path)
    cli.add_argument("reference", type=Path)
    cli.add_argument("--group-journal", type=Path)
    cli.add_argument("--group-report", type=Path)
    cli.add_argument("--details", action="store_true", help="include signed changes for four groups of eight scans")
    args = cli.parse_args()
    print(json.dumps(check(args.root, json.loads(args.report.read_bytes()),
                           json.loads(args.reference.read_bytes()), details=args.details,
                           group_root=args.group_journal,
                           group_report=json.loads(args.group_report.read_bytes())
                           if args.group_report else None), sort_keys=True))
