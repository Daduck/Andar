"""Untimed, order-balanced PostgreSQL read-limit diagnostic."""
import argparse
from pathlib import Path
from statistics import median
import tarfile
import uuid

from bench.observer import check_widths

from . import activity, capture, cpu_modes, demand, evidence as e, exposure, isolated
from . import observer, pressure, read_calls, slot, wait_trace

ORDER = (8, 128, 8, 128)
STAGE = "limit-check"


def counters(member):
    groups = member["groups"]
    workers = [w for g in groups for w in g["workers"]+g["births"]]
    final = groups[-1]
    result = dict(worker_count=len(final["workers"])+len(final["births"]),
                  births=sum(len(g["births"]) for g in groups),
                  throttles=sum(g["throttles"] for g in groups))
    for key in ("kernel_ticks", "user_ticks", "cpu_ns"):
        result["backend_"+key] = member["cpu"][key]
        result["worker_"+key] = sum(w[key] for w in workers)
    return result


def compare(pair):
    low, high = sorted(pair, key=lambda m: m["width"])
    e.require((low["width"], high["width"]) == (8, 128) and
              low["profile"] == high["profile"] and low["exposed"] and high["exposed"],
              "paired exposure")
    a, b = counters(low), counters(high)
    backend = b["backend_kernel_ticks"]-a["backend_kernel_ticks"]
    worker = b["worker_kernel_ticks"]-a["worker_kernel_ticks"]
    bound = a["worker_count"]+b["worker_count"]
    return dict(first=pair[0]["width"], low=a, high=b, backend=backend, worker=worker,
                joint=backend < -2 and worker > bound)


def summarize(cells, reference):
    refs = {c["width"]: c["buffers"]["16"] for c in reference["cells"] if c["method"] == "worker"}
    results = {}
    for profile in exposure.PROFILES:
        rows = []
        for cell, first in zip(cells, ORDER, strict=True):
            e.require(cell["width"] == first and len(cell[profile]) == 3, "cell order")
            for i, pair in enumerate(cell[profile]):
                for side, member in enumerate(pair):
                    size = activity.limit_width(first, i, side)
                    e.require(member["width"] == size and
                              member["profile"] == refs[size][profile]["profile"], "width reference")
                rows.append(compare(pair))
        for size in (8, 128):
            group = [r for r in rows if r["first"] == size]
            e.require(len(group) == 6, "unbalanced order")
            results[f"{profile}-{size}"] = dict(joint=sum(r["joint"] for r in group),
                backend=median(r["backend"] for r in group), worker=median(r["worker"] for r in group),
                pairs=group)
    return dict(orders=results, shift=all(r["joint"] >= 4 for r in results.values()))


def study(root, prior, widths, probe, *, archive=None, host=None, reads=False, serial=False, waits=False, calibration=None):
    e.require((archive is None) != (host is None), "capture or replay")
    serial = serial or waits or calibration is not None
    reads = reads or serial
    stage = "serial-check" if serial else ("read-check" if reads else STAGE)
    if waits:
        stage = "wait-check"
    order = ORDER
    if calibration:
        stage = "demand-check"
        order = (24, 128, 24, 128)
    ref = pressure.read(prior/"request.json")
    candidate = ref["candidate"]
    build = pressure.read(widths/"build.json")
    e.require(pressure.read(probe/"build.json") == build, "probe environment")
    check = cpu_modes.read_probe((probe/"output").read_bytes(), "worker", fenced=True, reads=reads)
    sweep = "serial-widths" if serial else ("read-widths" if reads else "million")
    reference = exposure.study(widths, prior, sweep)
    if reads:
        read_calls.qualify(reference)
    if serial:
        traces = check_widths.check(widths, reference, overlap=True)["overlap"]
        read_calls.serial_gate(traces)
    e.require(reference["eligible_mib"] == [16], "width gate")
    identity = dict(stage=stage, build=build, candidate=candidate, probe=e.digest(check),
                    width_report=e.digest(reference))
    if calibration:
        verified = wait_trace.calibrate(calibration)
        e.require(verified["build"] == build and verified["binary"]["builds"][0] == candidate["builds"][0],
                  "diagnostic environment")
        candidate = verified["binary"]
        identity.update(calibration=e.digest(verified), diagnostic=candidate)
    if archive is not None:
        packet = archive.read_bytes()
        info = wait_trace.packet_info(packet) if calibration else capture.inspect_packet(packet, ref["original"])
        e.require(info == candidate, "packet")
        e.require(isolated.prepare(root) == build, "capture environment")
        pressure.save(root/"request.json", dict(identity, nonces=[uuid.uuid4().hex for _ in order]))
    request = pressure.read(root/"request.json")
    nonces = request["nonces"]
    e.require(request == dict(identity, nonces=nonces) and pressure.read(root/"build.json") == build
              and len(nonces) == len(set(nonces)) == 4 and "0"*32 not in nonces, "limit identity")
    cells, receipts = [], []
    for index, (width, nonce) in enumerate(zip(order, nonces)):
        path = root/f"cell-{index}"
        if archive is not None:
            observer.launch(path, "worker", width, True, packet, stock_only=True, binary=True,
                            exposure=stage, nonce=nonce)
        cell = exposure.cell(path, "worker", width, candidate["builds"], stage, nonce)
        cells.append(cell)
        with tarfile.open(path/"output", "r:") as raw:
            receipts.append(raw.extractfile("activity").read())
    e.require(len({c["generation"] for c in cells}) == 4, "repeated fixture")
    if host is not None:
        e.require(host.read_bytes().replace(b"\r\n", b"\n") == b"".join(receipts), "host transcript")
    if calibration:
        return dict(cells=cells, summary=demand.summarize(cells, reference, traces))
    summarize_cells = read_calls.summarize if reads else summarize
    return dict(cells=cells, summary=summarize_cells(cells, reference))


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("root", "prior", "widths", "probe"):
        cli.add_argument(name, type=Path)
    mode = cli.add_mutually_exclusive_group(required=True)
    mode.add_argument("--run", type=Path)
    mode.add_argument("--host-log", type=Path)
    counter = cli.add_mutually_exclusive_group()
    counter.add_argument("--demand", type=Path, help="use a calibrated diagnostic and vary look-ahead")
    counter.add_argument("--waits", action="store_true", help="collect stock IO plans at concurrency one")
    counter.add_argument("--serial", action="store_true", help="repeat read study at concurrency one")
    counter.add_argument("--reads", action="store_true", help="compare adjacent limits with process I/O")
    args = cli.parse_args()
    with slot.exclusive():
        report = study(args.root, args.prior, args.widths, args.probe,
                       archive=args.run, host=args.host_log, reads=args.reads, serial=args.serial,
                       waits=args.waits, calibration=args.demand)
        if args.run:
            pressure.save(args.root/"pending.json", report)
        else:
            print(e.encode(report))
