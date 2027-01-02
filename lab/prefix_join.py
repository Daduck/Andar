"""Join synthetic process receipts to historical terminal metadata offline."""
import argparse
import hashlib
import json
from pathlib import Path
import tempfile

from . import evidence as e, handoff, scheduled, shadow_capacity, window_review


def join(epoch, keys, messages):
    """Seal once after both halves. Any anomaly poisons the entire batch."""
    pending = {(i, kind) for i in range(len(keys)) for kind in ("match", "terminal")}
    e.require(pending and epoch > 0 and len(set(keys)) == len(keys))
    for generation, i, kind, key in messages:
        e.require(generation == epoch and (i, kind) in pending and key == keys[i], "stale")
        pending.remove((i, kind))
    e.require(not pending, "unfinished")
    return sum(k[-1] for k in keys)


def inputs(history, screen, sync, worker):
    for method, root in (("sync", sync), ("worker", worker)):
        prefixes = []
        report = window_review.review(root, prefixes=prefixes)
        e.require(report["method"] == method and
                  sum(r[-1] for r in prefixes) ==
                  sum(row.get("eligible", 0) for row in report["events"].values()))
        yield method, [(method, *row) for row in prefixes]
    raw = (history/"confirmation.json").read_bytes()
    e.require(hashlib.sha256(raw).hexdigest() == shadow_capacity.CONFIRMATION)
    members = []
    scheduled.shadow_volume.retention(json.loads(raw), history/"forward-matrix", members=members)
    e.require(len(members) == 40 and [hashlib.sha256(m).hexdigest() for m in members]
              == shadow_capacity.read_screen(screen)["widths"])
    for j, member in enumerate(members):
        e.require(len(member) >= 2048)
        yield f"width-{j}", [("7c.3", j, i, n) for i, n in enumerate(member[:2048])]


def fixture(keys):
    tags = [hashlib.sha256(e.encode(k).encode()).digest()[:8] for k in keys]
    e.require(len(set(tags)) == len(keys))
    return b"".join(bytes([key[-1]])+tag for key, tag in zip(keys, tags))


def check(keys, wrong=False):
    case = ("fixture", 4, 2, 200, 900, "steady", "ipc")
    with tempfile.TemporaryDirectory() as folder, handoff.session(case, 60, len(keys)) as s:
        for role in handoff.ROLES:
            path = Path(folder)/role
            data = bytearray(fixture(keys))
            if role == "reader" and wrong:
                data[1] ^= 1
            path.write_bytes(data)
            s.start(role, fixture=path)
        if wrong:
            e.require(s.children["reader"].wait(s.left()) == 77)
            s.control("retire")
            s.reap()
            s.control("seal", code=76)
            return
        for child in s.children.values():
            e.require(child.wait(s.left()) == 0)
        s.control("seal")
        offers, matches = {}, []
        for line in s.log("writer").read_text().splitlines():
            if line.startswith("producer "):
                owner = int(line.split()[1])
                continue
            tag, *row = line.split()
            i, due, width, issue, held, sent, ok, used, seen, failed, skipped = map(int, row)
            e.require(tag == "offer" and i not in offers and i % 4 == owner and
                      0 <= i < len(keys) and width == keys[i][-1] and due == i*200000 and
                      due <= issue <= held <= sent and not skipped and 0 <= used <= 512 and
                      ((ok == 1 and seen-failed == width) or
                       (ok == 0 and seen == 512 and 0 <= seen-failed < width)))
            offers[i] = ok
        e.require(len(offers) == len(keys))
        for line in s.log("reader").read_text().splitlines():
            if line.startswith("consumer "):
                lane = int(line.split()[1])
                continue
            tag, idx, got, done = line.split()
            i = int(idx)
            e.require(tag == "match" and i % 2 == lane and int(got) <= int(done))
            matches.append(i)
        accepted = [i for i in range(len(keys)) if offers[i]]
        e.require(sorted(matches) == accepted)
        positions = {i: j for j, i in enumerate(accepted)}
        expected = [keys[i] for i in accepted]
        replies = [(s.epoch, positions[i], "match", keys[i]) for i in matches]
        terminals = [(s.epoch, positions[i], "terminal", keys[i]) for i in reversed(accepted)]
        count = join(s.epoch, expected, replies+terminals)
        e.require(join(s.epoch, expected, terminals+replies) == count)
        return dict(ranges=len(keys), pages=sum(k[-1] for k in keys), admitted=count,
                    refused=sum(keys[i][-1] for i in offers if not offers[i]),
                    keys=e.digest(keys))


def run(*paths):
    rows = {}
    for name, keys in inputs(*paths):
        if name in ("sync", "worker"):
            check(keys, wrong=True)
        rows[name] = check(keys)
    return rows


if __name__ == "__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    for name in ("history", "screen", "sync", "worker"):
        cli.add_argument(name, type=Path)
    args = cli.parse_args()
    print(e.encode(run(args.history, args.screen, args.sync, args.worker)))
