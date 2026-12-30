"""Recompute the guest control directly from PostgreSQL JSON, without lab imports."""
import argparse
from decimal import Decimal
import hashlib
import json
from pathlib import Path
import tarfile


def require(condition, label):
    if not condition:
        raise ValueError(label)


def scans(raw):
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


def schedule(raw, method, *, rejected=False):
    """Recount both snapshots by task identity, without the lab decoder."""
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
            pid, parent, start, cpu, queue, slices = map(int, nums)
            require(min(pid, parent, start) > 0 and pid != parent, "identity")
            table[role, pid, parent, start] = (cpu, queue, slices)
        require(len({k[1] for k in table}) == len(rows) and len({k[2] for k in table}) == 1,
                "process set")
        tasks.append(table)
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


def check(root, report, reference, *, details=False):
    request = json.loads((root/"request.json").read_bytes())
    rejected = report.get("rejected") == "worker growth"
    require("rejected" not in report or (rejected and request["stage"] == "scheduler"), "rejection")
    encoded = json.dumps(reference, sort_keys=True, separators=(",", ":")).encode()
    require(request["stage"] in ("million-stock", "guarded-stock", "scheduler", "group-stock")
            and reference["eligible_mib"] == [16]
            and request["width_report"] == hashlib.sha256(encoded).hexdigest(), "reference")
    order = [(m, w) for m in ("sync", "worker") for w in (8, 128)]
    pairs = []
    for (method, width), cell, source in zip(order, report["cells"], reference["cells"], strict=True):
        require(all((c["method"], c["width"]) == (method, width) for c in (cell, source)), "order")
        directory = root/f"{method}-{width}"
        path = directory/"output"
        receipt = json.loads((directory/"receipt.json").read_bytes())
        digest = hashlib.sha256()
        with path.open("rb") as stream:
            for block in iter(lambda: stream.read(1024**2), b""):
                digest.update(block)
        require(digest.hexdigest() == receipt["sha256"], "journal")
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
                    for j, member in zip(range(2), pair["members"], strict=True):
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
    verdict["passed"] = not rejected and all(verdict.values())
    require(all(report[k] == v for k, v in verdict.items()), "verdict")
    result = dict(verdict, pairs=len(pairs), scans=len(pairs)*64, unstable=sum(not p["stable"] for p in pairs))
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
    cli.add_argument("--details", action="store_true", help="include signed changes for four groups of eight scans")
    args = cli.parse_args()
    print(json.dumps(check(args.root, json.loads(args.report.read_bytes()),
                           json.loads(args.reference.read_bytes()), details=args.details), sort_keys=True))
