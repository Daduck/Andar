"""Gated cost study of the mapped observer on a disposable, split-CPU guest."""
import argparse
import re
from pathlib import Path
import tempfile
import uuid
import zlib

from . import activity, evidence as e, exposure, forward, frozen, isolated, observer
from . import observer_events as ev, pressure, slot

# Identifies this registered trial only. Never accept a newly selected passing subset.
PACKET = "cda9c52a290a7c615da55cba923f6c6e48ac2139dc8216a7549d36be638e3165"
INPUTS = {
    "stock.json": "a1c17eb9618393eaad331900f55610a0c38c103b9644efe84884f05826273ad4",
    "stock-check.json": "023c1ec0f67c8b21d3f1527943d3918f1b09c680b318035331964bf1a64499ee",
    "mapped.json": "d325845c4a6a105f76230ffded1aafc5cc2f10a409cec57ed8a3773c9b200ca9",
}
FIXED_PACKET = "7cdd787676ddffdc6ff618e8c665a87b10352794b06e88a403f149165a4af436"
FIXED_INPUTS = {
    **INPUTS,
    "mapped.json": "507f12e046a12f41b90eae5ca1933400b509b7869fdafd62bac2cf60a67a001b",
    "initial.json": "b871da92fc7049219d587c6def1d3cfc79ac4af27f05016c1e5058490c992be0",
    "initial-check.json": "92c94f068b244701320f926b456bbf2c293fe98d300af68c3b317a297f6e0932",
}


FORWARD_INPUTS = {
    **FIXED_INPUTS,
    "qualified.json": "3e4613ae3b1ace8017318410f8cf7b2786687c2ac9bd07ec341343f09010a3bd",
    "qualified-check.json": "5e7c255db26007585234cda0a3d22df7862176e0c9e3abd6a8a14624cf060a77",
}


def prerequisites(fixed, forwarding):
    e.require(not forwarding or fixed, "forwarding requires fixed settings")
    return FORWARD_INPUTS if forwarding else FIXED_INPUTS if fixed else INPUTS


def qualify(prior, *, fixed=False, forwarding=False):
    for name, digest in prerequisites(fixed, forwarding).items():
        e.require(frozen.sha((prior/name).read_bytes()) == digest, "unverified prerequisite")
    stock = pressure.read(prior/"stock.json")
    check = pressure.read(prior/"stock-check.json")
    e.require(stock["passed"] and check["passed"] and check["pairs"] == 24 and not check["unstable"]
              and pressure.read(prior/"mapped.json")["eligible_mib"] == [16], "cost gate")
    return stock


def expand(raw):
    stream = zlib.decompressobj(wbits=31)
    out = stream.decompress(raw, (32 << 20)+1)
    e.require(stream.eof and len(out) <= 32 << 20 and not stream.unused_data, "compressed trace")
    return out


VALIDATION = "152db1315b1171f13b4d5c0327344bac0b837175ee0f5680220f528135863563"
CONFIRMATION = "forward-units-v2"


def launch(path, method, width, packet, nonce, relay=None, *, confirmation=False):
    prelude = ("exposure=mapped-cost\n"+(observer.HERE/"exposure.sh").read_text()+
               "\ncat >scheduler.sh <<'SAMPLE'\n"+(observer.HERE/"scheduler.sh").read_text()+
               f"\nSAMPLE\nnonce={nonce}\npacket_size={len(packet)}\n")
    if confirmation:
        e.require(relay is not None, "missing relay")
        prelude += "confirmation_arm=B\n"
    if relay is not None:
        prelude += forward.prelude(packet, relay)
        packet += relay
    tickets = list(activity.tickets(nonce, method, width, cost=True))
    observer.run_cell(path, method, width, True, False, True, prelude, packet, tickets)


def cell(path, method, width, nonce, builds, reference, stock, *, forwarding=False, confirmation=False):
    data = observer.files(path)
    e.require(data.pop("stage") == b"mapped-cost\n" and data.pop("builds").decode().splitlines() == builds
              and data.pop("cell") == f"{method} {width} 1\n".encode() and
              not data.pop("setup.events"), "cost identity")
    if confirmation:
        from .restarts import intervention
        pauses = data.pop("restarts").decode().splitlines()
        e.require(forwarding and len(pauses) == 24, "pause schedule")
    receipts = data.pop("activity")
    audit = activity.audit(receipts, nonce, method, width, cost=True)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        export = scratch/"output"
        export.write_bytes(data.pop("export.tar"))
        meta, raw, _ = frozen.inspect(frozen.unpack(export), method, rows=1_000_000)
        catalog = meta["manifest"]
        mapping = {}
        for name, target in catalog["mapping"].items():
            _, database, rel = target.split("/")
            size = meta["heap" if name == "fixture" else "index"]
            mapping[1663, int(database), int(rel), 0] = (catalog["offsets"][name+".bin"], size)
        e.require(all((r["method"], r["width"]) == (method, width) for r in (stock, reference)),
                  "cell order")
        result = dict(method=method, width=width, activity=audit, generation=meta["generation"])
        indices = []
        for profile in exposure.PROFILES:
            target = reference["buffers"]["16"][profile]["profile"]
            e.require(all(m["profile"] == target for p in stock[profile] for m in p["members"]),
                      "changed reference work")
            members, samples = [], []
            for i in range(6):
                pair = []
                for side in range(2):
                    name = f"{profile}-{i}-{side}"
                    mapped = i > 0 and i%2 == side
                    if mapped:
                        key = name+".events"
                        e.require(key not in data, "duplicate trace")
                        trace = expand(data.pop(key+".gz"))
                        data[key], count = ev.decode_mapped(trace, data.pop(name+".count"))
                    row = exposure.member(data, name, method, width, mapping, indices, mapped,
                                          rows=1_000_000, stage="mapped-cost")
                    e.require(row["exposed"] and row["profile"] == target, "different work")
                    if mapped:
                        e.require(count == 2*row["operations"] and not row["width_failures"],
                                  "missing event or wide read")
                        if forwarding:
                            e.require(data.pop(name+".exit") == b"0\n", "relay failed")
                            row["relay"] = forward.audit(data.pop(name+".relay"), trace)
                    if confirmation:
                        row["delay_us"] = intervention(pauses.pop(0), name, "B")
                    row["mapped"] = mapped
                    pair.append(row)
                members.append(pair)
                samples.append([[m["us"], m["reads"], m["hits"]] for m in pair])
            result[profile] = dict(pairs=members, cost=ev.timing(samples))
        e.require(not data, "unclassified record")
        (scratch/"pages.bin").write_bytes(raw)
        (scratch/"observed.txt").write_text("".join(f"{i}\n" for i in indices))
        meta["observations"] = len(indices)
        frozen.oracle(scratch, meta, "pack")
        frozen.oracle(scratch, meta, "verify")
        result["pages"] = len(indices)
        return result, receipts


def unit_identity(name, attempt, previous=None, *, window_sha=None):
    """Pseudonymous identifiers for a private comparison on one Linux guest."""
    e.require(attempt in (1, 2), "unit attempt")
    study = "forward-units-v1"
    if window_sha is not None:
        e.require(re.fullmatch("[a-f0-9]{64}", window_sha), "window digest")
        study = CONFIRMATION
    if previous is None:
        machine = Path("/etc/machine-id").read_text().strip()
        boot_id = Path("/proc/sys/kernel/random/boot_id").read_text().strip()
        e.require(re.fullmatch("[a-f0-9]{32}", machine) and machine != "0"*32, "guest identity")
        guest = e.digest([study, machine])
        boot = e.digest([study, uuid.UUID(boot_id).hex])
    else:
        e.require("guest" in previous and "boot" in previous, "missing guest or boot identity")
        guest, boot = previous["guest"], previous["boot"]
        e.require(all(re.fullmatch("[a-f0-9]{64}", s) for s in (guest, boot)), "private identity")
    identity = dict(study=study, name=name, attempt=attempt, guest=guest, boot=boot)
    if window_sha is not None:
        identity.update(window=window_sha, validation=VALIDATION, arm="B")
    return identity


def study(root, prior, *, archive=None, host=None, fixed=False, forwarding=False, relay=None,
          unit=None, attempt=None, rehearsal=False, window_sha=None):
    e.require((archive is None) != (host is None), "capture or replay")
    selected = activity.schedule(forwarding, unit)
    e.require((unit is None) == (attempt is None), "unit and attempt required together")
    confirmation = window_sha is not None
    e.require(not confirmation or (fixed and forwarding and unit and not rehearsal), "confirmation scope")
    part = None
    if rehearsal:
        e.require(unit and attempt in (1, 2), "rehearsal scope")
        part = dict(name=unit, attempt=attempt, study="local-rehearsal")
    elif unit is not None:
        previous = None if archive else pressure.read(root/"request.json")["unit"]
        part = unit_identity(unit, attempt, previous, window_sha=window_sha)
    stock = qualify(prior, fixed=fixed, forwarding=forwarding)
    e.require((relay is not None) == (forwarding and archive is not None), "relay input")
    binary = relay.read_bytes() if relay else None
    if binary is not None:
        e.require(frozen.sha(binary) == forward.RELAY, "relay digest")
    expected = FIXED_PACKET if fixed else PACKET
    if archive:
        packet = archive.read_bytes()
        e.require(frozen.sha(packet) == expected, "changed build")
        isolated.prepare(root)
    ref = root/"reference"
    reference = exposure.study(ref, prior, "mapped", archive)
    build = pressure.read(root/"build.json")
    candidate = pressure.read(ref/"request.json")["candidate"]
    e.require(reference["eligible_mib"] == [16] and candidate["packet"] == expected and
              build == pressure.read(ref/"build.json"), "mapped precheck")
    if archive or part:
        from bench.observer.check_widths import check
        e.require(check(ref, reference)["eligible_mib"] == [16], "independent precheck")
    request = root/"request.json"
    if archive and rehearsal:
        pressure.save(root.parent/"ref.json", reference)
    nonce = ("0"*32 if rehearsal else uuid.uuid4().hex) if archive else pressure.read(request)["nonce"]
    identity = dict(nonce=nonce, build=build, reference=e.digest(reference),
                    prerequisites=prerequisites(fixed, forwarding))
    if forwarding:
        proof = forward.controls(root/"controls", candidate["builds"],
                                 packet=packet if archive else None, binary=binary)
        identity.update(relay=forward.RELAY, controls=e.digest(proof))
    if part:
        identity["unit"] = part
    if archive:
        pressure.save(request, identity)
    e.require(pressure.read(request) == identity and (nonce == "0"*32) == rehearsal, "study identity")
    cells, logs = [], []
    for method, width in selected:
        i = observer.CELLS.index((method, width))
        path = root/f"{method}-{width}"
        if archive:
            launch(path, method, width, packet, nonce, binary, confirmation=confirmation)
        row, log = cell(path, method, width, nonce, candidate["builds"],
                        reference["cells"][i], stock["cells"][i], forwarding=forwarding,
                        confirmation=confirmation)
        cells.append(row)
        logs.append(log)
    if host:
        e.require(b"".join(logs) == host.read_bytes().replace(b"\r\n", b"\n"), "external transcript")
    e.require(len({c["generation"] for c in cells}) == len(selected), "repeated generation")
    report = dict(cells=cells, reference=identity["reference"], build=build)
    if part:
        report.update(unit=part, nonce=nonce)
    else:
        report["passed"] = all(c[p]["cost"]["verdict"] == "within budget"
                               for c in cells for p in exposure.PROFILES)
    if forwarding:
        report.update(relay=forward.RELAY, controls=proof)
    return report


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("prior", type=Path)
    cli.add_argument("--fixed", action="store_true", help="use the registered fixed-settings packet")
    cli.add_argument("--forward", action="store_true", help="7c live metadata pass-through")
    cli.add_argument("--relay", type=Path, help="pinned peer executable for 7c capture only")
    cli.add_argument("--unit", help="registered forwarding configuration, requires --attempt")
    cli.add_argument("--attempt", type=int, choices=(1, 2))
    cli.add_argument("--window-sha256", help="7c.3 only, digest of the approved host window")
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run", type=Path)
    mode.add_argument("--host-log", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        result = study(args.root, args.prior, archive=args.run, host=args.host_log, fixed=args.fixed,
                       forwarding=args.forward, relay=args.relay, unit=args.unit, attempt=args.attempt,
                       window_sha=args.window_sha256)
        if args.run:
            pressure.save(args.root/"pending.json", result)
        else:
            print(e.encode(result))
