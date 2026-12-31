"""Guarded synthetic PostgreSQL controls for read timing and shared buffers."""
import argparse
from pathlib import Path
import re
from statistics import median, quantiles
import uuid

from . import activity, demand, evidence as e, frozen, isolated, memory_probe
from . import observer, pressure, scan_groups, slot, switch_probe, visibility, wait_trace

BUDGETS = (16, 128)
WIDTHS = (24, 128)
RESIDENCY = (16, 256)
CONTRASTS = {"16-128": (16, 128), "32-64": (32, 64)}
ANSWER = 3500003500000
LARGE = (128, 512)
AXIS = {"large": "profile", "placement": "width", "retained": "width", "fixed": "contrast", "sql": "mb", "cpu": "mb"}


def fixture(large):
    return (14000007000000, 8850) if large else (ANSWER, 4425)


def sql_axes(study):
    if study == "large":
        return {p: LARGE for p in ("cold", "stream")}
    if study == "placement":
        return {width: (16,) for width in WIDTHS}
    if study == "fixed":
        return CONTRASTS
    if study == "retained":
        return {width: RESIDENCY for width in WIDTHS}
    return {mb: WIDTHS for mb in BUDGETS}


def settings(study, axis, value):
    if study == "large":
        return value, 128
    if study == "fixed":
        return value, 128
    return (value, axis) if study in ("retained", "placement") else (axis, value)


def schedule(study):
    e.require(study in AXIS, "study")
    if study == "placement":
        for i in range(6):
            for mask in ("free", "split")[::(-1 if i % 2 else 1)]:
                for width in WIDTHS:
                    yield width, mask, i, [(16, "p")]*2
        return
    axes = sql_axes(study)
    for step in (WIDTHS if study == "cpu" else ("aa", "ab")):
        for i in range(6):
            for fixed, limits in axes.items():
                if study == "cpu":
                    sides = [(step, "n"), (step, "h")]
                elif step == "aa":
                    sides = [(limits[i % 2], "p")]*2
                else:
                    sides = [(w, "p") for w in limits]
                yield fixed, str(step), i, sides[::-1] if i % 2 else sides


def commands(study, nonces):
    cmds, tickets = [], []
    retained = study == "retained"
    profile = "stream" if retained else "cold"
    for nonce, (fixed, step, i, sides) in zip(nonces, schedule(study), strict=True):
        e.require(re.fullmatch("[0-9a-f]{32}", nonce) and nonce != "0"*32, "trial nonce")
        for j, (value, mode) in enumerate(sides):
            mb, width = settings(study, fixed, value)
            cmds.append(f"member {len(cmds)} {nonce} {mb} {width} {mode} {i%3} {j}")
            if study == "large":
                profile = fixed
                cmds[-1] += " split "+profile
            if study == "placement":
                cmds[-1] += " "+step
            for edge in ("open", "begin", "end"):
                tickets.append(f"{nonce}:worker-{width}-{profile}-{i%3}-{j}:{edge}")
    e.require(len(set(tickets)) == 144 and len(set(nonces)) == 24, "repeated nonce")
    return cmds, tickets


def program(cmds):
    scheduler = (observer.HERE/"scheduler.sh").read_text()
    script = (observer.HERE/"memory.sh").read_text()
    return (wait_trace.INIT+"cat >scheduler.sh <<'END'\n"+scheduler+"\nEND\n"+script+
            "\n".join(cmds)+"\n(cd results && tar -cf - -- *)\n")


def timings(raw, expected=None, *, large=False):
    total, heap = fixture(large)
    # Keep the query answer, the psql response time and the next stats row adjacent.
    times = re.findall(rb"^Time: (\d+)\.(\d{3}) ms$", raw, re.M)
    us = [int(a)*1000+int(b) for a, b in times]
    e.require(len(us) == 32 and min(us) > 0, "client times")
    parts = re.split(rb"^Time: \d+\.\d{3} ms\n", raw, flags=re.M)
    start = list(visibility.documents(parts[0]))
    e.require(len(start) == 4 and start[-1] == total, "warmup or first answer")
    prev = start[2]
    reads = expected if expected is not None else [heap]*32
    for part, n in zip(parts[1:], reads, strict=True):
        stats, answer = visibility.documents(part)
        e.require(answer == total and type(n) is int and 0 <= n <= heap and len(stats) == len(prev) == 2 and
                  all(type(n) is int and n >= 0 for n in stats+prev) and
                  stats == [prev[0]+n, prev[1]+heap-n], "stock answer or heap counters")
        prev = stats
    return start[:2], us


def member(data, index, mb, width, mode, ref, expected=None, placement=None, *, large=False):
    raw = data.pop(f"{index}.sql")
    sql = mode == "p"
    if sql:
        docs, times = timings(raw, expected, large=large)
    else:
        docs = list(visibility.documents(raw))
        e.require(len(docs) == 35 and docs.pop() == ANSWER, "diagnostic answer")
        times = [None]*32
    e.require(docs[0] == ["190000", f"{mb}MB", "100", "1", "off", "0", "worker",
                          f"{width}kB"], "server settings")
    samples = []
    for doc in docs[1:]:
        row = switch_probe.scan(doc, mode, width, False, pins=True, large=large)
        e.require((row["count"], row["capacity"]) == (ref["count"], ref["capacity"]),
                  "reference counts")
        if not sql:
            node, = doc[0]["Plan"]["Plans"]
            e.require(row["sequence"] == ref["sequence"], "reference ranges")
            row.update(wait_trace.trace(node, mode, row["count"], 4425, width))
        samples.append(row)
    raw_groups = [data.pop(f"{index}.at{n}") for n in scan_groups.EDGES]
    if placement:
        raw_groups = [scan_groups.verify_masks(shot, placement) for shot in raw_groups]
    groups = scan_groups.series(raw_groups, "worker", times, modes=True, fenced=True, reads=True,
                                resident=expected == [0]*32)
    m = dict(width=width, mode=mode, groups=groups, warmup=samples[0])
    if expected is not None:
        m.update(mb=mb, reads=expected)
    if sql:
        m["us"] = times
    else:
        m["io"] = samples[1:]
    return m


def sql_summary(pairs, kind="sql"):
    summary = {}
    for fixed in sql_axes(kind):
        control, changes, means = [], [], []
        for pair in pairs:
            if pair[AXIS[kind]] != fixed:
                continue
            a, b = [sum(m["us"]) for m in pair["members"]]
            if pair["step"] == "aa":
                control.append(100*(b-a)/a)
            else:
                if pair["ordinal"] % 2:
                    a, b = b, a
                means.append([a/32000, b/32000])
                changes.append(100*(a-b)/a)
        e.require(len(control) == len(changes) == 6, "SQL matrix")
        stable = all(abs(x) <= 5 for x in control)
        gain = median(changes) >= 5 and sum(x > 0 for x in changes) >= 5
        summary[str(fixed)] = dict(stable=stable, controls=control, means_ms=means, improvement=changes,
                                quartiles=quantiles(changes, n=4, method="inclusive"),
                                qualified_gain=stable and gain)
    return summary


def placement_summary(pairs):
    summary = {}
    for width in WIDTHS:
        for mask in ("free", "split"):
            rows = [p for p in pairs if p["width"] == width and p["step"] == mask]
            e.require([p["ordinal"] for p in rows] == list(range(6)), "placement matrix")
            for lo, hi in ((0, 32), (0, 8), (8, 32)):
                drift = []
                signs = {"voluntary": [], "involuntary": []}
                for p in rows:
                    a, b = [m["groups"][lo//8:hi//8] for m in p["members"]]
                    x, y = [sum(g["us"] for g in groups) for groups in (a, b)]
                    drift.append(100*(y-x)/x)
                    for key in signs:
                        u, v = [sum(g["backend"][key] for g in groups) for groups in (a, b)]
                        product = (v-u)*(y-x)
                        signs[key].append((product > 0) - (product < 0))
                summary[f"{width}-{mask}-{lo+1}-{hi}"] = dict(
                    drift=drift, median_abs=median(map(abs, drift)), **signs)
    return summary


def cpu_summary(pairs):
    result = {}
    for p in pairs:
        a, b = p["members"][::(-1 if p["ordinal"]%2 else 1)]
        for lo, hi in ((0, 32), (0, 8), (8, 32)):
            x, y = [demand.interval(m, lo, hi) for m in (a, b)]
            e.require(x["count"] == y["count"] and min(x["cpu"], y["cpu"]) > 0, "CPU totals")
            delta = {k: 100*(y[k]-x[k])/x["count"] for k in ("ahead", "waits", "signal")}
            delta["cpu"] = 100*(y["cpu"]-x["cpu"])/x["cpu"]
            key = f'{p["mb"]}-{p["step"]}-{lo+1}-{hi}'
            result.setdefault(key, []).append(delta)
    passed = {}
    for mb in BUDGETS:
        for width in WIDTHS:
            rows = result[f"{mb}-{width}-1-32"]
            e.require(len(rows) == 6, "CPU matrix")
            if (mb, width) == (16, 128):
                ok = all(abs(median(row[k] for row in rows)) < 10 for k in ("waits", "signal", "cpu"))
            else:
                ok = sum(min(-r["ahead"], r["waits"], r["signal"]) >= 40 and r["cpu"] >= 5
                         for r in rows) >= 5
            passed[f"{mb}-{width}"] = ok
    return dict(passed=passed, changes=result)


def run(root, kind, *, archive=None, host=None):
    e.require((archive is None) != (host is None), "capture or replay")
    ref = root/"reference"
    if archive:
        isolated.prepare(root)
    large = kind == "large"
    retained = kind == "retained" or large
    if retained:
        from . import retention
        reference = retention.study(ref, archive, large=large)
        e.require(reference["stable"] == list(LARGE if large else RESIDENCY), "retained reference")
    else:
        reference = memory_probe.study(ref, archive)
    build = pressure.read(root/"build.json")
    e.require(build == pressure.read(ref/"build.json"), "reference environment")
    refs = {}
    for axis, values in sql_axes(kind).items():
        for value in values:
            mb, width = settings(kind, axis, value)
            if retained:
                row = next(r for r in reference["profiles"][str(mb)] if r["width"] == width)
                expected = [4425-32*i for i in range(1, 33)] if mb == 16 else [0]*32
                if large:
                    e.require(len(row["reads"]) == 32 and
                              (min(row["reads"])*4 >= 3*8850 if mb == 128 else max(row["reads"]) == 0),
                              "large exposure")
                else:
                    e.require(row["reads"] == expected, "retained exposure")
                refs[mb, width] = row["warm"]
                continue
            rows = [r for order in reference["orders"] for mode in "nh"
                    for r in order[f"{mb}-{width}{mode}"]]
            e.require(len({r["sequence"] for r in rows}) == 1, "unstable ranges")
            refs[mb, width] = rows[0]
    identity = dict(study=kind, build=build, reference=e.digest(reference))
    if archive:
        pressure.save(root/"request.json", dict(identity, nonces=[uuid.uuid4().hex for _ in range(24)]))
    request = pressure.read(root/"request.json")
    nonces = request["nonces"]
    e.require(request == dict(identity, nonces=nonces), "study identity")
    cmds, tickets = commands(kind, nonces)
    if archive:
        packet = archive.read_bytes()
        e.require(frozen.sha(packet) == memory_probe.PACKET, "capture packet")
        script = ("profile=stream\n" if retained else "")+program(cmds)
        if large:
            script = "fixture_rows=2000000\n"+script
        isolated.execute(root, 2048, 900, script, packet, admission=tickets)
        pressure.save(root/"receipt.json", dict(sha256=frozen.sha((root/"output").read_bytes())))
    data = observer.files(root)
    builds = data.pop("builds").decode().splitlines()
    if retained:
        e.require(builds[0] == memory_probe.STOCK+"  local/bin/postgres", "stock identity")
    else:
        e.require(builds == pressure.read(ref/"cal/request.json")["builds"], "server identity")
    transcript = data.pop("activity")
    if host:
        e.require(transcript == host.read_bytes().replace(b"\r\n", b"\n"), "external host log")
    records = [activity.validate(line, ticket) for line, ticket in
               zip(transcript.decode("ascii").splitlines(), tickets, strict=True)]
    pairs = []
    for fixed, step, ordinal, sides in schedule(kind):
        pair = dict(step=step, ordinal=ordinal, members=[])
        pair[AXIS[kind]] = fixed
        for j, (value, mode) in enumerate(sides):
            mb, width = settings(kind, fixed, value)
            reads = reference["profiles"][str(mb)][0]["reads"] if retained else None
            if large and fixed == "cold":
                reads = [8850]*32
            mask = "split" if large else (step if kind == "placement" else None)
            row = member(data, 2*len(pairs)+j, mb, width, mode, refs[mb, width], reads, mask, large=large)
            if kind == "fixed":
                row["mb"] = mb
            pair["members"].append(row)
        pairs.append(pair)
    e.require(not data, "extra measurements")
    if kind == "placement":
        summary = placement_summary(pairs)
    else:
        summary = cpu_summary(pairs) if kind == "cpu" else sql_summary(pairs, kind)
    return dict(**identity, samples=sum(r[0] for r in records), gap=max(r[1] for r in records),
                pairs=pairs, summary=summary)


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("study", choices=tuple(AXIS))
    cli.add_argument("root", type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run", type=Path)
    mode.add_argument("--host-log", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        result = run(args.root, args.study, archive=args.run, host=args.host_log)
        if args.run:
            pressure.save(args.root/"pending.json", result)
        else:
            print(e.encode(result))


if __name__ == "__main__":
    main()
