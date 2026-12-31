"""Audit only transport coverage in sealed cells of an externally stopped 7c trial."""
import argparse
from pathlib import Path

from bench.observer import check_cost, check_widths
from . import activity, evidence as e, forward, observer, pressure, range_cost


def prefix(root, host, nonce):
    e.require(not (root/"pending.json").exists(), "unexpected report")
    stop = activity.diagnose(host, cost=True)
    e.require(stop["state"] in {"active", "busy", "gap", "unknown"}, "no external refusal")
    transcript = host.read_bytes().replace(b"\r\n", b"\n")
    e.require(nonce != "0"*32 and transcript.startswith(nonce.encode()+b":"), "different run")
    sealed = stop["completed"]//24
    for i, (method, width) in enumerate(observer.CELLS):
        receipt = root/f"{method}-{width}"/"receipt.json"
        e.require(receipt.is_file() == (i < sealed), "unexpected sealed cells")
    return stop, sealed, transcript


def inspect(root, prior, host):
    range_cost.qualify(prior, fixed=True, forwarding=True)
    request = pressure.read(root/"request.json")
    stop, sealed, transcript = prefix(root, host, request["nonce"])
    candidate = pressure.read(root/"reference"/"request.json")["candidate"]
    e.require(candidate["packet"] == range_cost.FIXED_PACKET and request["relay"] == forward.RELAY
              and request["prerequisites"] == range_cost.FORWARD_INPUTS, "unexpected inputs")
    faults = forward.controls(root/"controls", candidate["builds"])
    e.require(request["controls"] == e.digest(faults) and faults == check_cost.controls(root/"controls"),
              "fault controls")
    counts = dict(records=0, batches=0, live_scans=0, pending=0)
    for method, width in observer.CELLS[:sealed]:
        files = observer.files(root/f"{method}-{width}")
        log = files["activity"]
        activity.audit(log, request["nonce"], method, width, cost=True)
        e.require(transcript.startswith(log) and files["builds"].decode().splitlines() ==
                  candidate["builds"], "different host or builds")
        transcript = transcript[len(log):]
        for profile in ("stream", "cold"):
            for pair in range(1, 6):
                label = f"{profile}-{pair}-{pair%2}"
                trace = range_cost.expand(files[label+".events.gz"])
                e.require(len(trace) == 64*int.from_bytes(files[label+".count"], "little")
                          and files.pop(label+".exit") == b"0\n", "failed stream")
                check_widths.count(trace, len(trace)//64, width//8, mapped=True)
                raw = files.pop(label+".relay")
                row = forward.audit(raw, trace)
                e.require(check_cost.packets(raw, trace) == row, "different packet counts")
                for key in counts:
                    counts[key] += row[key]
        e.require(not any(k.endswith((".exit", ".relay")) for k in files), "unexpected log")
    # No SQL costs, verdicts or information from an unsealed cell.
    return dict(stop=stop, sealed=sealed, **counts)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "prior", "host"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    from . import slot
    with slot.exclusive():
        print(e.encode(inspect(args.root, args.prior, args.host)))
