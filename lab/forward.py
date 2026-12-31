"""Audit live copies of published A2 metadata. No read can affect a SQL answer."""
import tempfile
from pathlib import Path

from . import evidence as e, frozen, observer, observer_events as ev

RELAY = "6442e79eecda052ca65e92aae75f925906c4b22803c56000bc48281ed3f231ee"
OUTCOMES = {"refuse": 10, "exit": 11, "corrupt": 12, "delay": 0}


def prelude(packet, binary):
    e.require(frozen.sha(binary) == RELAY, "relay digest")
    return ((observer.HERE/"relay.sh").read_text()+
            f"\npacket_size={len(packet)}\nrelay_size={len(binary)}\nrelay_sha={RELAY}\n")


def audit(raw, trace, *, probe=False):
    # Every acknowledged packet records the reservation counter after its echo.
    # Require progress strictly before the next phase marker was even reserved.
    slots, tail = divmod(len(trace), 64)
    e.require(not tail and 0 < slots <= 524288, "relay slots")
    steps = [i+1 for i in range(slots) if trace[64*i:64*i+2] == b"M2"]
    e.require(len(steps) == (2 if probe else 35), "relay boundaries")
    edges = [] if probe else list(zip(steps[2:-1], steps[3:], strict=True))
    sent = watermark = batches = peak = live = copy = echo = longest = residence = 0
    remaining = None
    lines = raw.decode("ascii").splitlines()
    e.require(lines and len(lines) <= slots+2, "relay log")
    cpu, relay_ns, peer_us = lines.pop().split()
    e.require(cpu == "cpu" and relay_ns.isdigit() and peer_us.isdigit(), "relay CPU")
    for line in lines:
        tag, *values = line.split()
        e.require(all(n.isdecimal() for n in values), "relay counter")
        if tag == "finish":
            e.require(values == [str(sent)] and remaining is None, "relay finish")
            remaining = slots-sent
            continue
        high, end, ack, copied, elapsed, waited = map(int, values)
        e.require(tag == "batch" and watermark <= high <= ack <= slots and
                  sent < end <= min(high, sent+256) and waited >= copied+elapsed, "relay packet")
        if live < len(edges) and end > edges[live][0]:
            e.require(remaining is None and ack < edges[live][1], "no live progress")
            live += 1
        peak = max(peak, high-sent)
        longest = max(longest, elapsed)
        residence = max(residence, waited)
        copy += copied
        echo += elapsed
        sent, watermark = end, ack
        batches += 1
    e.require(sent == slots and live == len(edges) and remaining is not None, "incomplete relay")
    return dict(records=sent, bytes_each_way=64*sent, live_scans=live, batches=batches,
                peak=peak, pending=remaining, copy_ns=copy, echo_ns=echo, longest_echo_ns=longest,
                max_residence_ns=residence, relay_ns=int(relay_ns), peer_us=int(peer_us))


def controls(path, builds, *, packet=None, binary=None):
    if packet:
        script = "exposure=mapped-cost\nrelay_probe=1\n"+prelude(packet, binary)
        observer.run_cell(path, "worker", 128, True, False, True, script, packet+binary, None)
    from .range_cost import expand
    files = observer.files(path)
    e.require(files.pop("cell") == b"worker 128 1\n" and not files.pop("setup.events")
              and files.pop("builds").decode().splitlines() == builds, "relay control")
    with tempfile.TemporaryDirectory() as tmp:
        export = Path(tmp)/"output"
        export.write_bytes(files.pop("export.tar"))
        meta, _, _ = frozen.inspect(frozen.unpack(export), "worker", rows=1_000_000)
    mapping = {}
    for name, rel in meta["manifest"]["mapping"].items():
        _, database, node = rel.split("/")
        mapping[1663, int(database), int(node), 0] = (
            meta["manifest"]["offsets"][name+".bin"], meta["heap" if name == "fixture" else "index"])

    result = {}
    for mode, status in OUTCOMES.items():
        e.require(files.pop(mode+".sql") == b"3500003500000\n"*2 and
                  files.pop(mode+".exit") == f"{status}\n".encode(), "SQL or peer outcome")
        trace = expand(files.pop(mode+".events.gz"))
        decoded, count = ev.decode_mapped(trace, files.pop(mode+".count"))
        groups = ev.parse(decoded, mapping, 16)
        e.require(list(groups) == ["first", "retry"] and all(groups.values()) and
                  count == 2*sum(map(len, groups.values())) and
                  all(r.status == 1 and not fault for group in groups.values() for r, _, fault in group),
                  "missing control reads")
        log = files.pop(mode+".relay")
        if status:
            e.require(not log, "successful batch on failed peer")
            result[mode] = status
        else:
            report = audit(log, trace, probe=True)
            e.require(report["longest_echo_ns"] >= 30_000_000, "delay not observed")
            result[mode] = report
    e.require(not files, "control records")
    return result
