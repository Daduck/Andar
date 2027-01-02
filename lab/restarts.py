"""7c.2 stock-only restart trial. No relay, byte hook or SQL substitution."""
import argparse
from decimal import Decimal
from pathlib import Path
import re
import tempfile
import uuid

from bench.observer import check_cost, check_widths
from . import activity, evidence as e, exposure, frozen, isolated, observer, pressure, range_cost, slot

ORDER = "ABBA"
STUDY = "restart-v1"


def choice(reports):
    e.require([r["arm"] for r in reports] == list(ORDER), "calibration order")

    def score(arm):
        groups = [r["cold"] for r in reports if r["arm"] == arm]
        return max(g[0]["drift"] for g in groups), sum(not p["stable"] for g in groups for p in g)
    a, b = score("A"), score("B")
    return dict(arm="B" if b[0] < a[0] and b[1] <= a[1] else "A",
                calibration=[e.digest(r) for r in reports])


def qualifies(reports):
    e.require(len(reports) == 2, "two holdout boots")
    return all(r["stream"][0]["stable"] and all(p["stable"] for p in r["cold"]) for r in reports)


def intervention(line, name, arm):
    key, label, start, end = line.split()
    e.require(key == name and label == arm and all(re.fullmatch(r"[0-9]{10}\.[0-9]{6}", s)
              for s in (start, end)), "restart identity")
    elapsed = int((Decimal(end)-Decimal(start))*1000000)
    e.require((0 <= elapsed < 500000 if arm == "A" else 2000000 <= elapsed < 3000000),
              "restart interval")
    return elapsed


def pair(left, right):
    delta = right["us"]-left["us"]
    return dict(members=[left, right], drift=100*abs(delta)/left["us"],
                stable=20*abs(delta) <= left["us"])


def capture(path, packet, nonce, arm):
    prelude = (f"exposure=mapped-cost\nrestart_arm={arm}\n"
               + (observer.HERE/"exposure.sh").read_text()
               + "\ncat >scheduler.sh <<'SAMPLE'\n"+(observer.HERE/"scheduler.sh").read_text()
               + f"\nSAMPLE\nnonce={nonce}\npacket_size={len(packet)}\n")
    tickets = list(activity.tickets(nonce, "sync", 8, cost=True))
    observer.run_cell(path, "sync", 8, True, True, True, prelude, packet, tickets)


def read_cell(path, request, reference, builds, host):
    data = observer.files(path)
    e.require(data.pop("stage") == b"mapped-cost\n" and data.pop("builds").decode().splitlines() == builds
              and data.pop("cell") == b"sync 8 1\n" and not data.pop("setup.events"), "cell identity")
    with tempfile.TemporaryDirectory() as work:
        export = Path(work)/"snapshot"
        export.write_bytes(data.pop("export.tar"))
        meta, _, _ = frozen.inspect(frozen.unpack(export), "sync", rows=1000000)
    log = data.pop("activity")
    audit = activity.audit(log, request["nonce"], "sync", 8, cost=True)
    if host:
        e.require(host.read_bytes().replace(b"\r\n", b"\n") == log, "different host receipt")
    records = data.pop("restarts").decode().splitlines()
    e.require(len(records) == 24, "restart count")
    result = dict(**request, generation=meta["generation"], activity=audit)
    for profile in ("stream", "cold"):
        target = reference["cells"][0]["buffers"]["16"][profile]["profile"]
        rows = []
        for i in range(12):
            name = f"{profile}-{i//2}-{i%2}"
            elapsed = intervention(records.pop(0), name, request["arm"])
            row = exposure.member(data, name, "sync", 8, {}, [], False,
                                  rows=1000000, stage="mapped-cost")
            e.require(row["profile"] == target and row["exposed"], "page work")
            row.update(mapped=False, delay_us=elapsed)
            rows.append(row)
        result[profile] = [pair(a, b) for a, b in zip(rows[::2], rows[1::2], strict=True)]
    e.require(not data, "unexpected record")
    return result


def recount(path, report, reference):
    import tarfile
    with tarfile.open(check_cost.journal(path), "r:") as archive:
        for profile in ("stream", "cold"):
            target = reference["cells"][0]["buffers"]["16"][profile]["profile"]
            for i, record in enumerate(report[profile]):
                a, b = [check_cost.member(archive, f"{profile}-{i}-{j}", "sync", 8, False,
                                          target, row) for j, row in enumerate(record["members"])]
                e.require(a[1:] == b[1:] and (95*a[0] <= 100*b[0] <= 105*a[0]) == record["stable"],
                          "independent recount")


def study(root, prior, number, *, archive=None, host=None, lock=None, window_sha=None):
    if window_sha is not None:
        e.require(re.fullmatch("[0-9a-f]{64}", window_sha), "window digest")
    e.require((archive is None) != (host is None) and 1 <= number <= 6, "capture or replay")
    e.require((number > 4) == (lock is not None), "validation lock")
    decision = pressure.read(lock) if lock else None
    if decision is not None:
        e.require(set(decision) == {"arm", "calibration"} and decision["arm"] in ("A", "B")
                  and len(set(decision["calibration"])) == len(decision["calibration"]) == 4
                  and all(re.fullmatch("[0-9a-f]{64}", s) for s in decision["calibration"]), "decision")
    arm = ORDER[number-1] if number <= 4 else decision["arm"]
    range_cost.qualify(prior, fixed=True, forwarding=True)
    if archive:
        packet = archive.read_bytes()
        e.require(frozen.sha(packet) == range_cost.FIXED_PACKET, "changed build")
        isolated.prepare(root)
    ref = root/"reference"
    reference = exposure.study(ref, prior, "mapped", archive)
    build = pressure.read(root/"build.json")
    candidate = pressure.read(ref/"request.json")["candidate"]
    e.require(reference["eligible_mib"] == [16] and candidate["packet"] == range_cost.FIXED_PACKET
              and build == pressure.read(ref/"build.json"), "width check")
    e.require(check_widths.check(ref, reference)["eligible_mib"] == [16], "width recount")
    file = root/"request.json"
    previous = None if archive else pressure.read(file)
    unit = range_cost.unit_identity("sync-8", 1, None if archive else previous["unit"])
    unit["study"] = STUDY
    nonce = uuid.uuid4().hex if archive else previous["nonce"]
    request = dict(build=build, reference=e.digest(reference), nonce=nonce, arm=arm,
                   number=number, unit=unit, decision=decision)
    if window_sha is not None:
        request["window"] = window_sha
    path = root/"sync-8"
    if archive:
        pressure.save(file, request)
        capture(path, packet, nonce, arm)
    e.require(pressure.read(file) == request and nonce != "0"*32, "study identity")
    report = read_cell(path, request, reference, candidate["builds"], host)
    recount(path, report, reference)
    if archive:
        pressure.save(root/"pending.json", report)
    else:
        e.require((root/"pending.json").read_bytes() == e.encode(report).encode(), "capture mismatch")
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("prior", type=Path)
    cli.add_argument("number", type=int)
    cli.add_argument("--lock", type=Path)
    cli.add_argument("--window-sha256")
    source = cli.add_mutually_exclusive_group(required=True)
    source.add_argument("--run", type=Path)
    source.add_argument("--host-log", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        result = study(args.root, args.prior, args.number, archive=args.run, host=args.host_log,
                       lock=args.lock, window_sha=args.window_sha256)
        if args.host_log:
            print(e.encode(result))
