"""Paired bootstrap evaluation of synthetic fault sweeps."""
import argparse
import json
import random
from pathlib import Path
from statistics import mean
from .sweep import sweep

def paired_effect(rows, metric="success", resamples=2000, seed=42):
    if not rows or resamples<1:
        raise ValueError("nonempty rows and positive resamples required")
    if metric not in {"success","ticks","steps"}:
        raise ValueError("unsupported metric")
    differences=[float(r["recover"][metric])-float(r["abort"][metric]) for r in rows]
    rng=random.Random(seed)
    n=len(differences)
    draws=sorted(mean(rng.choices(differences,k=n)) for _ in range(resamples))
    def quantile(p):
        return draws[int(p*(len(draws)-1))]
    return {"n":n,"recover_minus_abort":mean(differences),
            "bootstrap_95_percent":[quantile(0.025),quantile(0.975)],
            "resamples":resamples}

def evaluate(seed=42,trials=100,resamples=2000):
    data=sweep(seed,trials)
    rows=data["rows"]
    groups={k:[r for r in rows if r["regime"]==k] for k in sorted({r["regime"] for r in rows})}
    return {"scope":"synthetic grid only; intervals conditional on scenario generator",
            "seed":seed,"trials":trials,
            "overall":{m:paired_effect(rows,m,resamples,seed) for m in ("success","ticks","steps")},
            "by_regime":{k:{m:paired_effect(g,m,resamples,seed) for m in ("success","ticks","steps")}
                         for k,g in groups.items()},
            "rows":rows}

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed",type=int,default=42)
    parser.add_argument("--trials",type=int,default=100)
    parser.add_argument("--resamples",type=int,default=2000)
    parser.add_argument("--output",type=Path)
    args=parser.parse_args()
    result=evaluate(args.seed,args.trials,args.resamples)
    if args.output:
        args.output.parent.mkdir(parents=True,exist_ok=True)
        args.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps({k:v for k,v in result.items() if k!="rows"},indent=2))

if __name__=="__main__":
    main()
