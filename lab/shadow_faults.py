"""Exercise offline publication races and response failures. No SQL or live files."""
from collections import Counter
from io import BytesIO
from pathlib import Path
import tempfile

from . import evidence as e, frozen, shadow, slot


def compare(reader, request, before, current, primary):
    """Only return a disposition. A shadow reply can never replace primary bytes."""
    try:
        status, data = shadow.receive(reader, request)
    except shadow.Truncated:
        return "truncated"
    except shadow.Unmatched:
        return "unmatched"
    if status:
        return {1: "stale", 2: "ineligible", 3: "failed"}[status]
    _, _, generation, _, count, _ = shadow.FRAME.unpack(request)
    if generation != before[0]:
        return "stale"
    if current() != before:
        return "changed"
    e.require(len(primary) == count*frozen.PAGE, "primary length")
    return "matched" if data == primary else "mismatch"


def fixture(path, generation):
    path.mkdir()
    raw = b"".join(bytes([generation+i])*frozen.PAGE for i in range(4))
    (path/"pages.bin").write_bytes(raw)
    (path/"observed.txt").write_bytes(b"0\n1\n")
    frozen.oracle(path, dict(generation=generation, pages=4, observations=2), "pack")
    return raw


def exercise(root, sources, old, new):
    # Damage the second page of an isolated copy, never the original or an open file.
    bad = root/f"damaged-{old}"
    bad.mkdir()
    original = root/str(old)
    damaged = bytearray((original/"frozen.v1").read_bytes())
    damaged[32+frozen.PAGE+8] ^= 1
    (bad/"frozen.v1").write_bytes(damaged)
    outcomes = Counter()
    for case, expected in [
        ("control", "matched"), ("wrong generation", "stale"),
        ("out of range", "ineligible"), ("switch", "changed"),
        ("switch back", "changed"), ("corruption", "failed"),
        ("sequence", "unmatched"), ("short", "truncated"), ("bytes", "mismatch"),
    ]:
        before = published = (old, 0)
        source = bad if case == "corruption" else original
        primary = sources[old][:2*frozen.PAGE]
        with shadow.responder(source, old, 4) as (writer, reader):
            request = shadow.submit(writer, 1, new if case == "wrong generation" else old,
                                    3 if case == "out of range" else 0, 2)
            if case in ("switch", "switch back"):
                published = (new, published[1]+1)
                if case == "switch back":
                    published = (old, published[1]+1)
            if case in ("sequence", "short", "bytes"):
                # Intercept one complete real response, then inject one transport defect.
                frame = bytearray(reader.read(shadow.FRAME.size+len(primary)))
                e.require(frame == request+primary, "unexpected response before injection")
                if case == "short":
                    frame.pop()
                else:
                    frame[4 if case == "sequence" else -1] ^= 1
                reader = BytesIO(frame)
            outcome = compare(reader, request, before, lambda: published, primary)
            e.require(outcome == expected, "fault disposition")
            outcomes[outcome] += 1
        # Discard each stream. Only a fresh reader for the current publication may recover.
        gen = published[0]
        with shadow.responder(root/str(gen), gen, 4) as (writer, reader):
            request = shadow.submit(writer, 1, gen, 0, 2)
            outcome = compare(reader, request, published, lambda: published, sources[gen][:len(primary)])
            e.require(outcome == "matched", "reader recovery")
            outcomes["recovered"] += 1
    return outcomes


def study():
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        sources = {i: fixture(root/str(i), i) for i in (21, 42)}
        left = exercise(root, sources, 21, 42)
        right = exercise(root, sources, 42, 21)
        e.require(left == right, "asymmetric outcomes")
        return dict(left+right)


if __name__ == "__main__":
    with slot.exclusive():
        print(e.encode(study()))
