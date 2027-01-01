"""Replay complete 7c.2 histories before freezing a selection or testing it."""
import argparse
from pathlib import Path
import re

from . import activity, evidence as e, forward_units, pressure, restarts, slot


def frequencies(transcript, samples):
    values = []
    for line, entry in zip(transcript.splitlines(), samples.splitlines(), strict=True):
        key, speeds = entry.split()
        e.require(key == line.split()[0], "frequency identity")
        if speeds == "unknown":
            values.append(None)
            continue
        row = speeds.split(",")
        e.require(1 <= len(row) <= 256 and all(re.fullmatch(r"[0-9]{1,5}", v) for v in row),
                  "frequency sample")
        values.append([int(v) for v in row])
    return values


def summarize(report):
    result = {}
    for profile in ("stream", "cold"):
        pairs = report[profile]
        members = []
        for pair in pairs:
            for row in pair["members"]:
                groups = row["groups"]
                tasks = [g["backend"] for g in groups]+[w for g in groups for w in g["workers"]+g["births"]]
                e.require(len(groups) == 4 and sum(g["us"] for g in groups) == row["us"], "group sums")
                members.append(dict(us=row["us"], first_us=groups[0]["us"],
                                    later_us=row["us"]-groups[0]["us"],
                                    delay_us=row["delay_us"],
                                    births=sum(len(g["births"]) for g in groups),
                                    throttled_us=sum(g["throttled_us"] for g in groups),
                                    **{k: sum(t[k] for t in tasks)
                                       for k in ("cpu_ns", "queue_ns", "calls", "returned")}))
        result[profile] = dict(drift=[p["drift"] for p in pairs], members=members)
    return result


def verify(path, prior, number, lock):
    runs = path/"runs"
    host = path/"host.log"
    e.require(host.read_bytes() == (runs/"host.log").read_bytes(), "changed transcript")
    report = restarts.study(runs/"trial", prior, number, host=host, lock=lock)
    raw = e.encode(report).encode()+b"\n"
    e.require(all((runs/f"review-{i}.json").read_bytes() == raw for i in "ab"), "guest replay")
    return report


def combine(reports, identities, decision=None):
    e.require(len(reports) == (6 if decision else 4), "incomplete schedule")
    e.require(all(a["unit"]["study"] == restarts.STUDY and a["nonce"] != "0"*32
                  and a["build"] == reports[0]["build"] for a in identities), "mixed builds or study")
    e.require(len({r["unit"]["guest"] for r in identities}) == 1, "changed guest")
    for field in ("nonce", "reference"):
        e.require(len({r[field] for r in identities}) == len(identities), "repeated identity")
    e.require(len({r["unit"]["boot"] for r in identities}) == len(identities)
              and len({r["generation"] for r in reports}) == len(reports), "boot or generation reused")
    e.require([r["number"] for r in reports] == list(range(1, len(reports)+1)), "boot order")
    selected = restarts.choice(reports[:4])
    result = dict(choice=selected, reports=[e.digest(r) for r in reports],
                  groups=[summarize(r) for r in reports])
    if decision:
        e.require(selected == decision and all(r["decision"] == decision and r["arm"] == selected["arm"]
                  for r in reports[4:]), "changed calibration")
        result["stable"] = restarts.qualifies(reports[4:])
    return result


def replay(root, lock=None):
    count = 6 if lock else 4
    e.require({p.name for p in root.iterdir()} == {str(i+1) for i in range(count)}, "unexpected boots")
    reports, identities, history = [], [], []
    for n in range(1, count+1):
        parent = root/str(n)
        entries = {p.name for p in parent.iterdir()}
        e.require(entries in ({"1"}, {"1", "2"}), "unexpected attempts")
        for attempt in range(1, len(entries)+1):
            path = parent/str(attempt)
            identity = pressure.read(path/"runs/trial/request.json")
            e.require(identity["number"] == n, "wrong attempt")
            identities.append(identity)
            e.require(activity.diagnose(path/"probe.log", cost=True, unit="sync-8")["state"] == "probe",
                      "missing probe")
            speeds = frequencies((path/"host.log").read_text(), (path/"host.log.mhz").read_text())
            check = dict(number=n, attempt=attempt, mhz=speeds, request=e.digest(identity))
            if attempt < len(entries):
                check["stop"] = forward_units.refusal(path, "sync-8", identity)
            else:
                report = verify(path, path/"runs/prior", n, lock if n > 4 else None)
                e.require(len(speeds) == 72, "missing frequency observations")
                reports.append(report)
            history.append(check)
    return dict(history=history, **combine(reports, identities, pressure.read(lock) if lock else None))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("--lock", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(replay(args.root, args.lock)))
