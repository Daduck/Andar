"""Recompute the four-unit forwarding matrix offline. No capture or retries here."""
import argparse
from pathlib import Path

from bench.observer import check_cost, forward_groups
from . import activity, evidence as e, forward, observer, pressure, range_cost, slot

UNITS = tuple(f"{m}-{w}" for m, w in observer.CELLS)


def refusal(folder, name, request):
    root, host = folder/"runs"/"trial", folder/"host.log"
    e.require(not (root/"pending.json").exists() and not (root/name/"receipt.json").exists(),
              "cannot replace a completed unit")
    stop = activity.diagnose(host, unit=name, cost=True)
    e.require(stop["state"] in {"active", "busy", "gap", "unknown"}
              and host.read_bytes().startswith(request["nonce"].encode()+b":"), "external refusal")
    return stop


def attempts(folder, name):
    """Require the complete first attempt or retain its refusal with a single replacement."""
    entries = {p.name for p in folder.iterdir()}
    e.require(entries in ({"1"}, {"1", "2"}), "unexpected attempts")
    history = []
    for number in range(1, len(entries)+1):
        path = folder/str(number)
        root = path/"runs"/"trial"
        request = pressure.read(root/"request.json")
        identity = range_cost.unit_identity(name, number, request["unit"])
        e.require(request["unit"] == identity and request["relay"] == forward.RELAY
                  and request["prerequisites"] == range_cost.FORWARD_INPUTS
                  and request["build"] == pressure.read(root/"build.json")
                  and request["nonce"] != "0"*32, "attempt identity")
        row = dict(unit=identity, nonce=request["nonce"], build=request["build"],
                   reference=request["reference"], host=e.file_hash([path/"host.log"]))
        if number < len(entries):
            row["stop"] = refusal(path, name, request)
        history.append(row)
    return history


def verify(folder, name, number):
    runs = folder/str(number)/"runs"
    root, host = runs/"trial", runs.parent/"host.log"
    e.require(host.read_bytes().replace(b"\r\n", b"\n") ==
              (runs/"host.log").read_bytes().replace(b"\r\n", b"\n"), "external transcript")
    result = range_cost.study(root, runs/"prior", host=host, fixed=True, forwarding=True,
                              unit=name, attempt=number)
    raw = e.encode(result).encode()
    e.require(raw == (root/"pending.json").read_bytes() and
              all((runs/f"review-{i}.json").read_bytes() == raw+b"\n" for i in ("a", "b")),
              "capture or replay disagreement")
    reference = pressure.read(runs/"ref.json")
    e.require(e.digest(reference) == result["reference"], "changed reference")
    recount = check_cost.check(root, result, reference, host)
    e.require(recount == pressure.read(runs/"check.json") and recount["receipts"] == 72
              and recount["scans"] == 768 and len(recount["summary"]) == 2, "independent recount")
    return result


def combine(histories, reports):
    all_attempts = [row for history in histories for row in history]
    build = all_attempts[0]["build"]
    e.require(all(row["build"] == build for row in all_attempts)
              and len({row["unit"]["guest"] for row in all_attempts}) == 1, "changed build or guest")
    for field in ("nonce", "reference"):
        e.require(len({r[field] for r in all_attempts}) == len(all_attempts), "repeated input")
    e.require(len({r["unit"]["boot"] for r in all_attempts}) == len(all_attempts), "repeated boot")
    cells, checks = [], []
    for name, history, result in zip(UNITS, histories, reports, strict=True):
        last = history[-1]
        e.require(all(result[key] == last[key] for key in ("unit", "nonce", "reference", "build"))
                  and "passed" not in result and result["unit"]["name"] == name, "wrong unit")
        cell, = result["cells"]
        e.require(name == f'{cell["method"]}-{cell["width"]}' and cell["activity"]["members"] == 24,
                  "incomplete unit")
        for profile in ("stream", "cold"):
            checks.append(cell[profile]["cost"]["verdict"])
        cells.append(cell)
    e.require(len({c["generation"] for c in cells}) == 4, "repeated generation")
    transport = forward_groups.describe(dict(cells=cells))
    e.require(sum(row["live_scans"] for row in transport) == 1280, "missing live scans")
    return dict(passed=all(v == "within budget" for v in checks), attempts=histories,
                cells=cells, transport=transport, reports=[e.digest(r) for r in reports])


def replay(root):
    e.require({p.name for p in root.iterdir()} == set(UNITS), "exact matrix required")
    histories = [attempts(root/name, name) for name in UNITS]
    reports = [verify(root/name, name, len(h)) for name, h in zip(UNITS, histories, strict=True)]
    return combine(histories, reports)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(replay(args.root)))
