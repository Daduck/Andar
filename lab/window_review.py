"""Reconcile stopped-cluster metadata. Never open relation files or accept page bytes."""
import argparse
import hashlib
from pathlib import Path
import re
import struct
import tarfile

from . import evidence as e, pressure

TOTAL = "8750175000"
ANSWERS = dict(stock=TOTAL, off=TOTAL, enabled=TOTAL, partial=TOTAL, error="58030:",
               cancel="57014", terminate="57P01", corrupt="XX001:", ignored=TOTAL,
               zero="8749995443")
STEPS = "initial hint freeze frozen rollback crash restart rewrite truncate refill".split()
LIMIT = 4096
WORD = struct.Struct("<16I")


def events(raw, method, name, address, *, prefixes=None):
    e.require(len(raw) == LIMIT*WORD.size, "mapping size")
    n, fault, *padding = WORD.unpack_from(raw)
    e.require(n < LIMIT and not any(padding) and fault == int(name in ("partial", "error"))
              and not any(raw[(n+1)*WORD.size:]), "mapping bounds")
    if name in ("stock", "off"):
        e.require(n == 0, "inactive")
        return {"records": n}
    e.require(n > 0)
    # A new mapping per boot prevents reuse across publications.
    active, generations, groups = {}, {}, {}
    for i in range(1, n+1):
        row = WORD.unpack_from(raw, i*WORD.size)
        phase, owner, worker, handle, lo, hi, block, width, offset, flags, status, done, crit = row[:13]
        generation = lo + (hi << 32)
        key = owner, handle, generation
        e.require(row[13:] == address and 1 <= width <= 16 and block+width <= 222, "locator")
        e.require(phase == 4 or status == done == 0)
        if phase == 1:
            e.require(worker == owner and handle not in active and
                      generations.get(handle, 0) < generation and offset == flags == 0, "generation")
            active[handle] = key
            generations[handle] = generation
            groups[key] = []
        else:
            e.require(phase in (2, 3, 4) and active.get(handle) == key and crit > 0, "orphan")
            if phase == 4:
                del active[handle]
        groups[key].append(row)
    e.require(not active, "unfinished")
    eligible, rejected, outcomes, remote = [], [], [], 0
    provisional = []
    retry = set()
    for records in groups.values():
        begin, *pages, end = records
        block, width = begin[6:8]
        status, done = end[10:12]
        e.require(end[8:10] == (0, 0) and all(
            r[6:8] == (block, width) and r[2] == end[2] for r in records[1:]), "completion")
        outcomes.append(status)
        if status == 1:
            e.require(done == width)
        elif status == 2:
            e.require(name == "partial" and done == 1 < width)
            retry.update(range(block+done, block+width))
            e.require(not retry.intersection(eligible), "premature retry")
        elif status == 3:
            e.require(name in ("ignored", "zero") and done == width == 1 and block == 0)
        else:
            e.require(status == 4 and ((name == "error" and not done) or
                      (name == "corrupt" and done == width == 1 and block == 0)))
        if prefixes is not None and status in (1, 2):
            provisional.append((name, *address, begin[1], end[2], *begin[3:8], status, done))
        cursor = 0
        for offset in range(width):
            failure = offset >= done or status == 4
            if offset < done:
                bits = {("corrupt", 0): 3, ("ignored", 0): 6, ("zero", 0): 10}.get(
                    (name, block+offset), 0)
                e.require(cursor < len(pages) and pages[cursor][0] == 2 and
                          pages[cursor][8:10] == (offset, bits), "verification")
                cursor += 1
                if not bits and status in (1, 2):
                    eligible.append(block+offset)
                    remote += end[1] != end[2]
                else:
                    rejected.append(block+offset)
            e.require(cursor < len(pages) and pages[cursor][0] == 3 and
                      pages[cursor][8:10] == (offset, int(failure)), "release")
            cursor += 1
        e.require(cursor == len(pages), "duplicate")
    special = dict(corrupt=4, error=4, partial=2, ignored=3, zero=3)
    e.require(sorted(s for s in outcomes if s != 1) == ([special[name]] if name in special else []))
    e.require(len(eligible) == len(set(eligible)) and retry.issubset(eligible))
    if name in ("cancel", "terminate", "error"):
        e.require(eligible and 0 in eligible, "no completed prefix")
    if name in ("enabled", "partial", "ignored", "zero"):
        e.require(sorted(eligible+rejected) == list(range(222)), "coverage")
    if name in ("ignored", "zero", "corrupt"):
        e.require(rejected == [0] and 0 not in eligible, "damaged")
    else:
        e.require(not rejected)
    e.require(not remote if method == "sync" else name != "enabled" or remote > 0)
    if prefixes is not None:
        prefixes.extend(provisional)
    return dict(records=n, ranges=len(groups), handles=len(generations), eligible=len(eligible),
                other_process=remote, damaged=len(rejected), unverified=sum(
                    r[0][7]-r[-1][11] for r in groups.values()))


def snapshots(files):
    rows = [line.split() for line in files["snapshots"].decode().splitlines()]
    e.require([r[0] for r in rows] == STEPS)
    observed = {}
    for label, path, size, digest in rows:
        e.require(re.fullmatch(r"base/\d+/\d+", path) and re.fullmatch("[0-9a-f]{64}", digest))
        e.require(size == ("0" if label == "truncate" else "8192"))
        if label not in ("initial", "freeze"):
            e.require(files[label+".sum"].strip() == (b"0" if label == "truncate" else b"35350"))
        observed[label] = path, digest
    e.require(len({observed[k][0] for k in STEPS[:7]}) == 1)
    e.require(len({observed[k][0] for k in ("restart", "rewrite", "truncate")}) == 3)
    e.require(observed["truncate"][0] == observed["refill"][0])
    return [b for a, b in zip(STEPS, STEPS[1:]) if observed[a][1] != observed[b][1]]


def locks(lines, rowlock):
    result = {}
    for label in (("share", "exclusive") if rowlock else ("plain", "frozen")):
        e.require(next(lines, None) == label, "fixture")
        before = next(lines)
        for sql in ("UPDATE tiny SET v=0", "TRUNCATE tiny", "VACUUM tiny", "VACUUM FULL tiny"):
            e.require(next(lines) == "blocked "+sql, "writer")
        row = next(lines) if rowlock else "not tested"
        e.require(not rowlock or row in ("row locked", "row blocked"))
        e.require(next(lines) == "35350", "read")
        after = next(lines)
        e.require(all(re.fullmatch("[a-f0-9]{64}", s) for s in (before, after)))
        e.require(next(lines) == "35351", "holder loss")
        result[label] = dict(row=row, changed=before != after)
    e.require(next(lines, None) is None)
    return result


def lifetime(lines, overlap):
    changes = {}
    for kind in ("plain", "frozen"):
        tag, name, before, after = next(lines).split()
        e.require((tag, name) == ("read", kind) and all(
            re.fullmatch("[a-f0-9]{64}", s) for s in (before, after)))
        changes[kind] = before != after
    for sql in ("UPDATE tiny SET v=0", "TRUNCATE tiny", "VACUUM tiny", "VACUUM FULL tiny",
                "ALTER TABLE tiny ADD COLUMN extra int", "SELECT * FROM tiny FOR UPDATE",
                "ALTER TABLE tiny ALTER COLUMN v TYPE bigint"):
        e.require(next(lines) == "blocked "+sql)
    for name in ("commit", "rollback", "subabort", "retained", "promoted", "cancel",
                 "terminate_copy", "terminate_compare", "crash"):
        commit = int(name in ("commit", "retained", "promoted"))
        e.require(next(lines) == f"release {name} 35351 {commit}", "source loss")
    e.require(next(lines) == "address rewrite truncate refill")
    auto = next(lines)
    e.require(auto in ("auto blocked", "auto considered", "auto unknown")
              and next(lines) == "auto completed")
    discarded = {}
    if overlap:
        for phase in ("copy", "compare"):
            tag, hook, held, pending = next(lines).split()
            e.require((tag, hook) == ("discard", phase) and held.isdecimal() and pending.isdecimal())
            e.require((int(held), int(pending)) == (5, 0) if phase == "copy" else
                      5 <= int(held) <= 512 and 1 <= int(pending) <= int(held)-4)
            discarded[phase] = [int(held), int(pending)]
    e.require(next(lines, None) is None)
    return dict(changed=changes, autovacuum=auto, discarded=discarded)


def seal(lines, guarded):
    """Keep the original counterexample reviewable without accepting it as a fix."""
    expected = ["role denied 6", "commit 1", "duplicate 0", "aborted 1", "rolled_seal 1",
                "replayed_seal 0", "lost_lock 0", "superseded 0", "current 1", "other_tx 0"]
    if guarded:
        expected.append("early_cleanup 0")
    expected += ["invalid consumed 6", "cancel blocked 3 retained 2",
                 "crash blocked 3 retained 2", "frozen snapshots equal"]
    expected += (["owner_issue 0", "switched_issue 0", "7", "owner_hint 0"] if guarded
                 else ["7", "owner_hint 1"])
    expected += ["owner changed", "pending 0" if guarded else "new_locator 0", "final 2 35350"]
    e.require(lines == expected, "different transaction outcome")
    return dict(committed=2, owner_changed=True, owner_provisional=not guarded, live=False)


def review(root, lock=None, *, prefixes=None):
    meta = pressure.read(root/"build.json")
    path = root/"output"
    e.require(meta["image"] == pressure.IMAGE and path.stat().st_size <= 8 << 20)
    e.require(pressure.read(root/"receipt.json") == dict(sha256=hashlib.sha256(path.read_bytes()).hexdigest()))
    if lock in ("seal", "original-seal"):
        e.require((root/"build.sha256").read_text() ==
                  "f1f0476af015a3a937a7afc3ae8acb7b82be660080d9cc2fa0f280635f1f4475")
        return dict(revision=meta["revision"],
                    controls=seal(path.read_text().splitlines(), lock == "seal"))
    if lock in ("lifetime", "overlap"):
        return dict(revision=meta["revision"],
                    controls=lifetime(iter(path.read_text().splitlines()), lock == "overlap"))
    if lock is not None:
        return dict(revision=meta["revision"],
                    controls=locks(iter(path.read_text().splitlines()), lock == "rowlock"))
    files = {}
    with tarfile.open(path, "r:") as archive:
        for record in archive:
            if record.name == "results" and record.isdir():
                continue
            e.require(record.isreg() and not record.sparse and record.name.startswith("results/")
                      and record.name[8:] not in files and record.size <= LIMIT*WORD.size)
            files[record.name[8:]] = archive.extractfile(record).read()
    expected = {"builds", "file", "method", "permissions", "snapshots"}
    expected.update(k+".sum" for k in STEPS if k not in ("initial", "freeze"))
    expected.update(k+suffix for k in ANSWERS for suffix in (".bin", ".answer"))
    e.require(files.keys() == expected)
    method = files["method"].decode().strip()
    e.require(method in ("sync", "worker"))
    locator = re.fullmatch(rb"base/(\d+)/(\d+)\n", files["file"])
    e.require(locator is not None)
    address = int(locator[1]), int(locator[2]), 0
    checks = {}
    verified = []
    for name, answer in ANSWERS.items():
        e.require(files[name+".answer"].decode().strip() == answer, name)
        checks[name] = events(files[name+".bin"], method, name, address, prefixes=verified)
    permissions = files["permissions"].decode().strip()
    e.require(permissions in ("35350", "denied"))
    builds = files["builds"].decode().splitlines()
    e.require(len(builds) == 2 and all(re.fullmatch("[a-f0-9]{64}  local/bin/"+exe, line)
              for exe, line in zip(("postgres", "window"), builds))
              and builds[0][:64] != builds[1][:64], "binaries")
    changed = snapshots(files)
    if prefixes is not None:
        prefixes.extend(verified)
    return dict(revision=meta["revision"], builds=builds,
                method=method, events=checks, changed=changed, read_only=permissions)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("journal", type=Path)
    parser.add_argument("--lock", choices=("lock", "rowlock", "lifetime", "overlap", "seal", "original-seal"))
    args = parser.parse_args()
    print(e.encode(review(args.journal, args.lock)))
