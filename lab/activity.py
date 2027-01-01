"""Private synchronous receipts for the guarded stock control."""
import os
from pathlib import Path
import queue
import re
import subprocess
import sys
import threading
import time

from . import evidence as e


GUARDED = ("guarded-stock", "scheduler", "group-stock", "cpu-stock", "split-stock")


def limit_width(first, pair, side, *, reads=False):
    e.require(first in (8, 128), "initial limit")
    if reads:
        steps = (8, 16, 24, 128)
        return steps[pair+side if first == 8 else 3-pair-side]
    return first if (pair+side) % 2 == 0 else (128 if first == 8 else 8)


def intervention(first, pair, side):
    e.require(first in (24, 128), "diagnostic order")
    schedule = ((24, "n"), (128, "n"), (24, "n"), (24, "h"), (128, "n"), (128, "h"))
    index = 2*pair+side
    return schedule[index if first == 24 else 5-index]


def tickets(nonce, method, width, *, alternate=False, reads=False, intervention_run=False, cost=False):
    e.require(re.fullmatch("[0-9a-f]{32}", nonce), "activity run")
    for profile in ("stream", "cold"):
        for pair in range(6 if cost else 3):
            for side in range(2):
                if intervention_run:
                    size, _ = intervention(width, pair, side)
                else:
                    size = limit_width(width, pair, side, reads=reads) if alternate else width
                for edge in ("open", "begin", "end"):
                    yield f"{nonce}:{method}-{size}-{profile}-{pair}-{side}:{edge}"


def sample(line, ticket):
    fields = line.split(" ")
    e.require(len(fields) == 6 and fields[0] == ticket
              and fields[1] in ("clear", "unknown", "gap", "busy", "active")
              and all(re.fullmatch("[0-9]{1,10}", n) for n in fields[2:]), "host admission")
    count, gap, elapsed, cpu = map(int, fields[2:])
    e.require(count >= 1 and gap <= elapsed <= count*gap and cpu <= 100, "host sample")
    return fields[1], count, gap, elapsed, cpu


def validate(line, ticket):
    state, count, gap, elapsed, cpu = sample(line, ticket)
    e.require(state == "clear" and gap <= 500, "host admission")
    return count, gap, elapsed, cpu


def audit(raw, nonce, method, width, *, alternate=False, reads=False, intervention_run=False, cost=False):
    lines = raw.decode("ascii").split("\n")
    expected = list(tickets(nonce, method, width, alternate=alternate, reads=reads,
                            intervention_run=intervention_run, cost=cost))
    e.require(lines.pop() == "" and len(lines) == len(expected), "missing host receipt")
    rows = [validate(line, key) for line, key in zip(lines, expected)]
    return dict(members=len(rows)//3, samples=sum(r[0] for r in rows),
                max_gap_ms=max(r[1] for r in rows), peak_cpu_pct=max(r[3] for r in rows))


def confirm(root, journal):
    """Compare the independent Windows transcript with all four sealed cell outputs."""
    from . import observer, pressure
    request = pressure.read(root/"request.json")
    e.require(request["stage"] in GUARDED, "guarded control required")
    e.require(request["nonce"] != "0"*32, "transport probe")
    records = []
    for method, width in observer.CELLS:
        raw = observer.files(root/f"{method}-{width}")["activity"]
        audit(raw, request["nonce"], method, width)
        records.append(raw)
    transcript = journal.read_bytes().replace(b"\r\n", b"\n")
    e.require(transcript == b"".join(records), "different host transcript")
    return transcript.count(b"\n")


def schedule(cost, unit):
    from . import observer
    if unit is None:
        return observer.CELLS
    cells = [(m, w) for m, w in observer.CELLS if f"{m}-{w}" == unit]
    e.require(cost and len(cells) == 1, "invalid forwarding unit")
    return cells


def diagnose(journal, *, cost=False, unit=None):
    """Describe a stopped host without treating its log as a verified run."""
    return diagnose_bytes(journal.read_bytes(), cost=cost, unit=unit)


def diagnose_bytes(data, *, cost=False, unit=None):
    cells = schedule(cost, unit)
    raw = data.replace(b"\r\n", b"\n")
    if not raw:
        return dict(state="empty", completed=0)
    rows = raw.decode("ascii").split("\n")
    e.require(rows.pop() == "", "truncated host record")
    nonce = rows[0].partition(":")[0]
    keys = [k for m, w in cells for k in tickets(nonce, m, w, cost=cost)]
    e.require(len(rows) <= len(keys), "extra host record")
    completed = samples = largest = 0
    state = "incomplete"
    for i, line in enumerate(rows):
        key = keys[i]
        decision, count, gap, _, _ = sample(line, key)
        samples += count
        largest = max(largest, gap)
        if decision != "clear" or gap > 500:
            e.require(i == len(rows)-1, "continued after refusal")
            state = decision if decision != "clear" else "gap"
        elif key.endswith(":end"):
            completed += 1
    if len(rows) == len(keys) and completed == len(keys)//3:
        state = "probe" if nonce == "0"*32 else "awaiting verification"
    return dict(state=state, completed=completed, last=keys[len(rows)-1].split(":", 1)[1],
                samples=samples, max_gap_ms=largest)


def reply(ticket):
    # A missing host must not hold the container open. Use an unbuffered
    # read so that a stalled peer cannot hold a Python stream lock at exit.
    result = queue.Queue()

    def receive():
        data = bytearray()
        while len(data) < 256:
            char = os.read(sys.stdin.fileno(), 1)
            if char == b"\n":
                result.put(bytes(data).rstrip(b"\r"))
                return
            if not char:
                break
            data.extend(char)
        result.put(b"")

    start = time.monotonic()
    print(ticket, flush=True)
    threading.Thread(target=receive, daemon=True).start()
    try:
        line = result.get(timeout=2).decode("ascii")
    except queue.Empty as err:
        raise TimeoutError("missing host reply") from err
    e.require(time.monotonic()-start <= 2, "late host reply")
    validate(line, ticket)
    return line


def exchange(cmd, packet, out, err, seconds, expected):
    """Only fixed, ordered control lines cross the pipe. Keep stdout for the archive."""
    with subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=out, stderr=subprocess.PIPE) as proc:
        timeout = threading.Timer(seconds, proc.kill)
        timeout.start()
        try:
            proc.stdin.write(packet)
            proc.stdin.flush()
            keys = iter(expected)
            for raw in proc.stderr:
                err.write(raw)
                err.flush()
                if raw.startswith(b"ADMIT "):
                    key = raw[6:].decode("ascii").rstrip("\r\n")
                    e.require(key == next(keys, None), "unexpected host request")
                    answer = reply(key)
                    proc.stdin.write((answer+"\n").encode("ascii"))
                    proc.stdin.flush()
            e.require(proc.wait() == 0 and next(keys, None) is None, "incomplete host checks")
        finally:
            timeout.cancel()


def main():
    import argparse
    cli = argparse.ArgumentParser(description=__doc__)
    mode = cli.add_mutually_exclusive_group()
    mode.add_argument("--probe", action="store_true", help="check the host pipe without a database")
    mode.add_argument("--diagnose", action="store_true", help="inspect only the private host log")
    cli.add_argument("--cost", action="store_true", help="probe or diagnose the 288-receipt schedule")
    cli.add_argument("--unit", help="one registered 72-receipt cost unit")
    cli.add_argument("root", type=Path, nargs="?")
    cli.add_argument("journal", type=Path, nargs="?")
    args = cli.parse_args()
    if args.unit and not args.cost:
        cli.error("--unit requires --cost")
    if args.probe and not args.root:
        for m, w in schedule(args.cost, args.unit):
            for ticket in tickets("0"*32, m, w, cost=args.cost):
                reply(ticket)
    elif args.diagnose and args.root and not args.journal:
        print(e.encode(diagnose(args.root, cost=args.cost, unit=args.unit)))
    elif args.cost:
        cli.error("use --cost with --probe or --diagnose JOURNAL. For cost replay use lab.range_cost")
    elif not args.probe and not args.diagnose and args.journal:
        print("Matching host receipts", confirm(args.root, args.journal))
    else:
        cli.error("use --probe, --diagnose JOURNAL or ROOT JOURNAL")


if __name__ == "__main__":
    main()
