"""Check both the row accounting and the binding to the file experiment."""

from . import evidence as e, reuse_plan as reuse

COUNTERS = set("""
cache_bytes slots metadata_and_flights_bytes reference_slots history_bytes
a_hits b_hits a_misses b_misses rereads source_bytes a_admissions scan_admissions
a_bypass b_bypass evictions history_returns scan_resets
""".split())


def validate(name, rows, expected):
    e.require(set(rows) == set(expected), "coverage")
    history = reuse.parameters(name)["tags"] * 16 if name in reuse.SPACE else 0
    for key, r in rows.items():
        w, kib = key.split("/")
        b = 0 if w in ("alone", "uniform") else 32768
        e.require(set(r) == COUNTERS | {"range_pages", "policy"} and r["policy"] == name and
                  all(type(r[k]) is int and r[k] >= 0 for k in COUNTERS))
        size = r["range_pages"]
        slots = r["reference_slots"]
        e.require(slots > 0 and (size is None or type(size) is int and 0 < size <= b))
        if w in ("below", "at", "above"):
            e.require(size == slots * {"below": 3, "at": 4, "above": 5}[w] // 4)
        e.require(r["history_bytes"] == history <= r["metadata_and_flights_bytes"] and
                  r["cache_bytes"] == r["metadata_and_flights_bytes"] + r["slots"] * 8192
                  and r["cache_bytes"] <= int(kib) * 1024, "allocation")
        if name == "direct":
            e.require(r["cache_bytes"] == r["a_hits"] == r["b_hits"] == 0)
        else:
            e.require(0 < r["slots"] <= slots and (r["slots"] < slots) == bool(history))
        if w.startswith("range-"):
            e.require(size == int(w.split("-")[1]), "coverage")
        if w in ("alone", "uniform"):
            e.require(size is None)
        misses = r["a_misses"] + r["b_misses"]
        e.require(r["a_hits"] + r["a_misses"] == 100000 and r["b_hits"] + r["b_misses"] == b
                  and r["a_admissions"] + r["a_bypass"] == r["a_misses"]
                  and r["scan_admissions"] + r["b_bypass"] == r["b_misses"]
                  and r["evictions"] <= r["a_admissions"] + r["scan_admissions"]
                  and r["history_returns"] <= misses and r["rereads"] <= misses
                  and r["source_bytes"] == 8192 * misses, "replay")


def check(job, result):
    stage = job["stage"]
    if stage in reuse.CELLS:
        validate(job["candidate"], result, reuse.CELLS[stage])
    elif stage == "preflight":
        key = job["workload"] + "/32768"
        e.require(set(job["names"]) == set(result["serial"]) == set(result["allocation"]))
        for name, row in result["serial"].items():
            validate(name, {key: row}, [key])
            e.require([row["cache_bytes"], row["slots"]] == result["allocation"][name]
                      and row["reference_slots"] == result["allocation"]["lru"][1], "allocation")
    elif job.get("depth") == 1:
        for role, row in result.items():
            predicted = job["serial"][job[role]]
            e.require(all(predicted[k.lower() + "_misses"] * job["epochs"] == row[k]["file_reads"]
                          for k in ("A", "B")), "replay")
