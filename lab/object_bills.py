"""Reconstruct private database bills and a compact 5b reader export."""
import argparse
import csv
from pathlib import Path

from . import evidence as e, object_eval as review, object_model as model, objects, slot


class Ledger(model.Model):
    """Bill each attempt once, including timeouts and rejected transfers."""

    def __init__(self, profile, seed, arm):
        super().__init__(profile, seed, arm)
        self.attempts = [0]*profile.databases
        self.wire = [0]*profile.databases

    def _transfer(self, now, job, error):
        before = self.transferred
        super()._transfer(now, job, error)
        self.wire[job.base[0]] += self.transferred-before

    def _complete(self, now, job, error):
        self.attempts[job.base[0]] += 1
        super()._complete(now, job, error)

    def bills(self):
        costs = [model.price(g, b) for g, b in zip(self.attempts, self.wire)]
        e.require(sum(self.attempts) == self.gets and sum(self.wire) == self.transferred
                  and sum(costs) == model.price(self.gets, self.transferred), "billing imbalance")
        return costs


def account(row):
    profile, seed = model.Profile(**row["profile"]), row["seed"]
    points, reports = list(model.lookups(profile, seed)), list(model.report(profile, seed))
    e.require(e.digest([points, reports]) == row["input"], "different offers")
    for arm in model.arms(profile):
        sim = Ledger(profile, seed, arm).run(points, reports if arm.pages else ())
        if arm == model.ALONE:
            reference = sim.answers[0], review.by_db(sim.answers[0], profile.databases)
        result = review.metrics(sim, reference)
        e.require(result == row["outcomes"][arm.name], "different service")
        for db, cost in enumerate(sim.bills()):
            yield dict(seed=seed, arm=arm.name, db=db, cost=cost, attempts=sim.attempts[db],
                       bytes=sim.wire[db], **result["tenants"][db])


def export(root, directory):
    view = objects.project(root)
    e.require(view["state"] == "Finished", "partial study")
    directory.mkdir(parents=True, exist_ok=False)
    with (directory/"databases.csv").open("x", encoding="utf-8", newline="") as stream:
        writer = None
        for record, row in objects.load(root):
            name = record["profile"]
            bills = {}
            for entry in account(row):
                if writer is None:
                    writer = csv.DictWriter(stream, fieldnames=["profile", *entry])
                    writer.writeheader()
                writer.writerow(dict(profile=name, **entry))
                bills[entry["arm"], entry["db"]] = entry
            seed = row["seed"]
            p = model.Profile(**row["profile"])
            for item in view["panels"][name]:
                arm = item["arm"]
                for key in ("paired", "interference"):
                    if key not in item:
                        continue
                    comparison = item[key]
                    effect = comparison["pairs"][seed-review.SEEDS.start]
                    ids = [effect["db"], effect["owner"], model.tenant(p, seed, 0), model.tenant(p, seed, 4)]
                    effect["service"] = [
                        [bills[side, db] for side in (comparison["base"], arm)] if db is not None else None
                        for db in ids]
    e.require(view["digest"] == e.digest(record), "changed journal")
    objects.write(directory/"5b.json", e.encode(view).encode())


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path)
    parser.add_argument("directory", type=Path)
    args = parser.parse_args()
    with slot.exclusive():
        export(args.root, args.directory)
