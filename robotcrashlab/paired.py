"""Paired seed-level uncertainty analysis; not a significance or novelty claim."""
import random,math
from statistics import mean
from collections import defaultdict
from .quality_gate import benchmark

BASELINE="source"
CANDIDATE="window"
METRICS=["enabled_fault_ticks","disabled_clean_ticks","detected"]

def quantile(values,q):
    if not values or not 0<=q<=1:raise ValueError("invalid quantile")
    a=sorted(values);pos=(len(a)-1)*q;lo=math.floor(pos);hi=math.ceil(pos)
    return a[lo]+(a[hi]-a[lo])*(pos-lo)

def interval(differences,draws=4000,seed=1729):
    d=list(differences)
    if len(d)<2 or draws<100 or not all(math.isfinite(x) for x in d):
        raise ValueError("need finite differences from at least two independent seeds")
    rng=random.Random(seed)
    boot=[mean(rng.choices(d,k=len(d))) for _ in range(draws)]
    return {"n":len(d),"mean_difference":mean(d),"ci95":[quantile(boot,.025),quantile(boot,.975)],
            "positive":sum(x>0 for x in d),"negative":sum(x<0 for x in d),"ties":sum(x==0 for x in d)}

def rows(data):
    for r in data["rows"]:
        yield r["regime"],r["seed"],r["metrics"]

def analyze(data,draws=4000):
    groups=defaultdict(dict)
    for regime,seed,metrics in rows(data):
        if seed in groups[regime]:raise ValueError("duplicate seed in regime")
        groups[regime][seed]=metrics
    if not groups:raise ValueError("empty experiment")
    result={}
    for regime,seedmap in sorted(groups.items()):
        result[regime]={}
        for metric in METRICS:
            pairs=[(m[BASELINE][metric],m[CANDIDATE][metric]) for _,m in sorted(seedmap.items())]
            values=[b-a for a,b in pairs]
            result[regime][metric]={**interval(values,draws),"baseline_mean":mean(a for a,b in pairs),
                                    "candidate_mean":mean(b for a,b in pairs)}
    return {"scope":"paired synthetic seed-level percentile bootstrap; marginal intervals without multiplicity adjustment",
            "baseline":BASELINE,"candidate":CANDIDATE,"draws":draws,"groups":result}

def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds",type=int,default=30)
    p.add_argument("--steps",type=int,default=160)
    p.add_argument("--draws",type=int,default=4000)
    p.add_argument("--output",type=Path,default=Path("results/paired.json"))
    a=p.parse_args()
    data=benchmark(a.seeds,a.steps)
    result=analyze(data,a.draws)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps({"analysis":result,"raw":data},indent=2,allow_nan=False)+"\n")
    print(json.dumps(result,indent=2,allow_nan=False))
if __name__=="__main__":main()
