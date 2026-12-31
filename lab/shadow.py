"""Offline differential reads over a private inherited stream. No live database."""
import argparse
from contextlib import contextmanager, ExitStack
import os
from pathlib import Path
import socket
import struct
import subprocess
import tempfile
from threading import Timer

from . import evidence as e, exposure, frozen, observer, observer_events as ev, slot

FRAME = struct.Struct("<4sQQIII")
BINARY = frozen.BINARY.with_name("shadow"+frozen.BINARY.suffix)


class Truncated(e.Invalid):
    """The reader ended before a complete frame."""


class Unmatched(e.Invalid):
    """A reply cannot be attributed to the outstanding request."""


def submit(writer, sequence, generation, start, count):
    request = FRAME.pack(b"ADR1", sequence, generation, start, count, 0)
    e.require(writer.write(request) == FRAME.size, "short request")
    writer.flush()
    return request


def receive(reader, request):
    reply = reader.read(FRAME.size)
    if len(reply) != FRAME.size:
        raise Truncated("truncated header")
    if reply[:28] != request[:28]:
        raise Unmatched("unmatched response")
    *_, count, status = FRAME.unpack(reply)
    e.require(status in (0, 1, 2, 3), "response status")
    if status:
        return status, b""
    e.require(1 <= count <= 16, "unbounded response")
    data = reader.read(count*frozen.PAGE)
    if len(data) != count*frozen.PAGE:
        raise Truncated("truncated response")
    return status, data


def exchange(writer, reader, sequence, generation, start, count, expected):
    request = submit(writer, sequence, generation, start, count)
    status, data = receive(reader, request)
    e.require(status == expected, "response status")
    return data


@contextmanager
def responder(path, generation, pages):
    with ExitStack() as stack:
        # Never create a listening socket. The child receives no path from the wire.
        if os.name == "nt":
            child = subprocess.PIPE
        else:
            parent, child = socket.socketpair(socket.AF_UNIX)
            stack.enter_context(parent)
            stack.enter_context(child)
            parent.settimeout(10)
        proc = stack.enter_context(subprocess.Popen(
            [BINARY, str(generation), str(pages)], cwd=path, stdin=child, stdout=child))
        deadline = Timer(300, proc.kill)
        deadline.start()
        try:
            if os.name == "nt":
                writer, reader = proc.stdin, proc.stdout
            else:
                child.close()
                writer = reader = stack.enter_context(parent.makefile("rwb"))
            yield writer, reader
            if os.name == "nt":
                writer.close()
            else:
                parent.shutdown(socket.SHUT_WR)
            e.require(reader.read(1) == b"" and proc.wait(timeout=10) == 0, "responder exit")
        finally:
            deadline.cancel()
            if proc.poll() is None:
                proc.kill()


def check_bytes(source, offset, data):
    e.require(source[offset:offset+len(data)] == data, "shadow mismatch")


def replay(path, cell):
    files = observer.files(path)
    ev.decode_cell(files, mapped=True)
    with tempfile.TemporaryDirectory() as tmp:
        scratch = Path(tmp)
        export = scratch/"output"
        export.write_bytes(files.pop("export.tar"))
        meta, raw, trace = frozen.inspect(frozen.unpack(export), cell["method"], rows=1_000_000)
        generation, pages = meta["generation"], meta["pages"]
        e.require(generation == cell["generation"], "changed export")
        ranges = {}
        for name, relpath in meta["manifest"]["mapping"].items():
            _, database, rel = relpath.split("/")
            size = meta["heap" if name == "fixture" else "index"]
            ranges[1663, int(database), int(rel), 0] = (meta["manifest"]["offsets"][name+".bin"], size)
        (scratch/"pages.bin").write_bytes(raw)
        (scratch/"observed.txt").write_bytes(trace)
        frozen.oracle(scratch, meta, "pack")
        results = dict(requests=0, advice=0, failures=0, partial=0, cancellations=0,
                       retry_ranges=0, retry_pages=0, compared=0, pages=0)
        with responder(scratch, generation, pages) as (writer, reader):
            sequence = 0

            def request(gen, first, count, status=0):
                nonlocal sequence
                sequence += 1
                return exchange(writer, reader, sequence, gen, first, count, status)

            # Negative controls are separate from the observed denominator.
            controls = dict(stale=0, ineligible=0)
            for gen, start, count, status in ((generation ^ 1, 0, 1, 1),
                                             (generation, pages, 1, 2), (generation, 0, 17, 2)):
                request(gen, start, count, status)
                controls["stale" if status == 1 else "ineligible"] += 1
            check_bytes(raw, 0, request(generation, 0, 1))
            for name in sorted(files):
                if not name.endswith(".events") or name == "setup.events":
                    continue
                groups = ev.parse(files[name], ranges, cell["width"]//8)
                for events in groups.values():
                    retry = set()
                    for row, _, fault in events:
                        results["requests"] += 1
                        if row.kind == "P":
                            results["advice"] += 1
                            continue
                        if row.status == 4:
                            results["failures"] += 1
                            continue
                        if fault and name == "cancel.events":
                            results["cancellations"] += 1
                        base, size = ranges[row.target()[:4]]
                        first = base+row.start
                        e.require(0 < row.done <= row.length <= size-row.start, "ineligible range")
                        data = request(generation, first, row.done)
                        check_bytes(raw, first*frozen.PAGE, data)
                        results["compared"] += 1
                        results["pages"] += row.done
                        if retry:
                            part = retry.intersection(range(first, first+row.done))
                            results["retry_ranges"] += bool(part)
                            results["retry_pages"] += len(part)
                            retry.difference_update(part)
                        if row.status == 2:
                            results["partial"] += 1
                            retry.update(range(first+row.done, first+row.length))
                    e.require(not retry, "missing retry")
        e.require(results["requests"] == cell["pairs"] ==
                  results["compared"]+results["advice"]+results["failures"]
                  and results["pages"] == cell["replayed"], "coverage")
        return dict(method=cell["method"], width=cell["width"], generation=generation,
                    rejected_controls=controls, **results)


def study(root, prior):
    reference = exposure.study(root, prior, "mapped")
    e.require(reference["eligible_mib"] == [16], "unqualified fixture")
    rows = [replay(root/f"{c['method']}-{c['width']}", c) for c in reference["cells"]]
    return dict(reference=e.digest(reference), cells=rows)


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("root", type=Path)
    cli.add_argument("prior", type=Path)
    args = cli.parse_args()
    with slot.exclusive():
        print(e.encode(study(args.root, args.prior)))
