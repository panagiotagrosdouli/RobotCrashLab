"""Windowed sensor quality gate for mixed-validity traffic on synchronized clocks."""
from collections import deque
from dataclasses import dataclass,field
from statistics import mean
from .source_watchdog import SourceWatchdog,scenario
from .watchdog import Watchdog

@dataclass
class QualityGate:
    window:int=6
    max_invalid:int=1
    source:SourceWatchdog=field(default_factory=SourceWatchdog)
    quality:deque=field(init=False)

    def __post_init__(self):
        if self.window<1 or not 0<=self.max_invalid<self.window:
            raise ValueError("invalid quality window")
        self.quality=deque(maxlen=self.window)

    def observe(self,now,stamp):
        valid=stamp is not None and self.source.observe(now,stamp)
        self.quality.append(bool(valid))
        return valid

    def check(self,now):
        fresh=self.source.check(now)
        return fresh and len(self.quality)==self.window and self.quality.count(False)<=self.max_invalid

def trial(seed,kind,steps=160):
    rows=scenario(seed,kind,steps)
    result={}
    for policy in ("receipt","source","window"):
        receipt=Watchdog();source=SourceWatchdog();quality=QualityGate()
        trace=[]
        for now,stamp,fault in rows:
            if policy=="receipt":
                if stamp is not None: receipt.observe(now)
                healthy=receipt.check(now)
            elif policy=="source":
                if stamp is not None: source.observe(now,stamp)
                healthy=source.check(now)
            else:
                quality.observe(now,stamp);healthy=quality.check(now)
            trace.append({"t":now,"fault":fault,"enabled":healthy,"source":stamp})
        start=steps//4;end=steps//2
        detection=next((round(r["t"]-rows[start][0],5) for r in trace[start:end] if not r["enabled"]),None) if kind!="clean" else None
        recovery=next((round(r["t"]-rows[end][0],5) for r in trace[end:] if r["enabled"]),None) if kind!="clean" else None
        result[policy]={"enabled_fault_ticks":sum(r["fault"] and r["enabled"] for r in trace),
                        "disabled_clean_ticks":sum(not r["fault"] and not r["enabled"] for r in trace),
                        "detected":detection is not None,"detection_s":detection,"recovery_s":recovery,"trace":trace}
    return result

def benchmark(seeds=30,steps=160):
    if seeds<1: raise ValueError("positive seed count required")
    kinds=("clean","dropout","replay","delay","reordered")
    rows=[{"seed":s,"regime":k,"metrics":trial(s,k,steps)} for k in kinds for s in range(seeds)]
    summary={}
    for k in kinds:
        summary[k]={}
        for p in ("receipt","source","window"):
            group=[r["metrics"][p] for r in rows if r["regime"]==k]
            summary[k][p]={m:mean(r[m] for r in group) for m in ("enabled_fault_ticks","disabled_clean_ticks","detected")}
            for m in ("detection_s","recovery_s"):
                observed=[r[m] for r in group if r[m] is not None]
                summary[k][p][m]={"mean":mean(observed) if observed else None,"observed":len(observed),"total":len(group)}
    return {"scope":"synthetic periodic sampling and synchronized clocks","rows":rows,"summary":summary}

def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds",type=int,default=30)
    p.add_argument("--steps",type=int,default=160)
    p.add_argument("--output",type=Path,default=Path("results/phase3.json"))
    a=p.parse_args()
    result=benchmark(a.seeds,a.steps)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result["summary"],indent=2))

if __name__=="__main__":main()
