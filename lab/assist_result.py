"""Frozen 7d.8b finite gates. A positive result alone never starts a job."""
import argparse
from pathlib import Path
from statistics import mean, median, quantiles

from . import assist as a, evidence as e


def quartiles(values):
    return quantiles(values,n=4,method="inclusive")


def decision(rows):
    e.require([tuple(row["case"]) for row in rows] == list(a.confirmation()),"series")

    def members(name,seed):
        return [r for r in rows if r["case"][0]==name and r["case"][4]==seed]

    def compare(name,metric):
        def change(x,y):
            if metric=="lost":
                return x-y
            return (1-y/x)*(100 if metric=="scheduled" else -100)

        def value(row):
            return row[metric][2] if metric=="scheduled" else row[metric]

        group = members(name,1201)
        noise = [change(value(group[i]),value(group[i+1])) for i in range(0,10,2)]
        control = quartiles(noise)
        band = max(abs(control[0]),abs(control[2]))
        pairs = []
        for seed in range(1301,1306):
            combine = mean if metric=="lost" else median
            pairs.append([combine(value(r) for r in members(name,seed) if r["case"][5]==p)
                          for p in ("legacy","rotate")])
        gains = [change(*p) for p in pairs]
        q = quartiles(gains)
        ok = q[0]>band if metric=="lost" else abs(control[1])<=5 and q[0]>=-5
        return dict(aa=noise,control=control,pairs=pairs,gains=gains,quartiles=q,passed=ok)

    cells = [r for r in rows if r["case"][4]!=1201]
    normal = [r for r in rows if r["case"][0].endswith("normal")]
    candidate = [r for r in cells if r["case"][5]=="rotate"]
    burst = compare("all","lost")
    latency = compare("normal","scheduled")
    rate = compare("normal","pages_s")
    gates = dict(resources=all(r["bound"] and r["cycles"] for r in rows),
                 normal=all(r["passed"] for r in normal),
                 isolated=all(r["passed"] for r in candidate if r["case"][0] in ("one","reader")),
                 latency=latency["passed"],rate=rate["passed"],burst=burst["passed"],
                 capacity=all(not r["lost"] and r["peak"]<512 for r in candidate))
    losses = {name:[sum(r["lost"] for r in cells if r["case"][0]==name and r["case"][5]==policy)
                    for policy in ("legacy","rotate")] for name in ("normal","one","reader","all")}
    return dict(gates=gates,losses=losses,latency=latency,rate=rate,burst=burst,
                eligible_for_review=all(gates.values()))


def timeline(rows):
    e.require([tuple(row["case"]) for row in rows] == list(a.confirmation()),"series")
    arms = {}
    for policy in ("legacy","rotate"):
        cells = [r for r in rows if r["case"][4]>=1301 and r["case"][5]==policy]
        bursts = [r for r in cells if r["case"][0]=="all"]
        normal = [r for r in cells if r["case"][0]=="normal"]
        buckets = [list(map(median,zip(*samples,strict=True)))
                   for samples in zip(*(r["timeline"] for r in bursts),strict=True)]
        e.require(len(buckets)==5 and all(len(b)==4 for b in buckets))
        arms[policy] = dict(pages=buckets,lossy=sum(bool(r["lost"]) for r in bursts),
                            recovery_ns=median(r["recovery"] for r in bursts),
                            normal_compare_ns=median(r["comparison_ns"] for r in normal),
                            normal_release_ns=median(r["release_ns"] for r in normal))
    return dict(offset_us=list(range(100,501,100)),
                order=["issued","published","released","refused"],medians=arms)


if __name__=="__main__":
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("journal",type=Path)
    cli.add_argument("--timeline",action="store_true",help="Reconstruct median burst counts")
    args = cli.parse_args()
    data = a.study(args.journal,a.confirmation(),details=args.timeline)
    print(e.encode(timeline(data) if args.timeline else decision(data)))
