"""Frozen Rust-only E7 inputs. Pool groups are independent of assistant software."""
from functools import lru_cache
from itertools import permutations

from . import endurance, replica

HOSTS = ("north", "south", "west")
WINDOW = 6 * 3600
GROUP_LIMITS = dict(seconds=73500, cpu_seconds=1249500, disk_mib=11520, trials=14500)
RECOVERY = "scale-recovery"
ORDER = (3, 2, 1)
PROBES = 160


def blocks():
    for index, order in enumerate(permutations((1, 2, 3))):
        for size in order:
            yield [(HOSTS[j % size], endurance.definition(
                f"scale-b{index}-{size}-{j}", "solo" if size == 1 else "dual",
                "mixed", 911000 + 6*index + j)) for j in range(6)]


def stream(size):
    workloads = ("mixed", "repeat", "alone", *replica.TRANSITION)
    for i in range(PROBES):
        cfg = endurance.definition(f"scale-w{size}-{i}", "probe",
                                   workloads[i % len(workloads)], 912000 + i)
        cfg["limits"].update(seconds=3600, cpu_seconds=61200)
        yield cfg


def schedule():
    yield None, dict(campaign=RECOVERY, version=1, profile="tiny", layer="simulation",
                     seeds=[910001], reference="lru", candidates=["clock", "scan-resistant"],
                     limits=dict(seconds=30, cpu_seconds=60, memory_mib=256, disk_mib=128,
                                 trials=1, attempt_seconds=25, retries=0))
    for block in blocks():
        yield from block
    for size in ORDER:
        for cfg in stream(size):
            yield None, cfg


@lru_cache(maxsize=1)
def definitions():
    return {cfg["campaign"]: cfg for _, cfg in schedule()}


def allowed(alias):
    targets = [cfg for target, cfg in schedule() if target == alias]
    if alias in ("north", "west"):
        targets.append(definitions()[RECOVERY])
    for size in ORDER:
        if alias in HOSTS[:size]:
            targets.extend(stream(size))
    return targets


def eligible(options, name, alias, generation, now):
    if name == RECOVERY:
        return generation in (1, 2) and alias == ("north", "west")[generation-1]
    if name.startswith("scale-b"):
        return generation == 1 and name in options.get("block", ())
    size = options.get("arm")
    return (generation == 1 and size in ORDER and alias in HOSTS[:size]
            and name.startswith(f"scale-w{size}-")
            and options["started"] <= now < options["started"] + WINDOW)
