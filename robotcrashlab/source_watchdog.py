"""Source-aware watchdog under synthetic synchronized-clock fault schedules."""
import math
import random
from statistics import mean
from dataclasses import dataclass,field
from .watchdog import Watchdog

@dataclass
class SourceWatchdog:
    timeout: float=0.35
    recovery_samples: int=3
    max_age: float=0.2
    strict: bool=False
    last_source: float | None=None
    receipt: Watchdog=field(init=False)

    def __post_init__(self):
        if not math.isfinite(self.max_age) or self.max_age<=0: raise ValueError("invalid maximum age")
        self.receipt=Watchdog(self.timeout,self.recovery_samples)

    def observe(self,now,source):
        if (not math.isfinite(now) or not math.isfinite(source) or source>now or
                now-source>self.max_age or (self.last_source is not None and source<=self.last_source)):
            # An invalid arrival can optionally latch the health gate closed.
            # Do not advance the accepted source watermark on rejection.
            if self.strict:
                self.receipt.healthy=False
                self.receipt.consecutive=0
            return False
        self.last_source=source
        self.receipt.observe(now)
        return True

    def check(self,now):
        healthy=self.receipt.check(now)
        if self.last_source is None or now-self.last_source>self.max_age:
            self.receipt.healthy=False
            self.receipt.consecutive=0
            return False
        return healthy

def scenario(seed,kind,steps=160):
    if steps<20 or kind not in ("clean","dropout","replay","delay","reordered"):
        raise ValueError("invalid scenario")
    rng=random.Random(seed)
    rows=[]
    for t in range(steps):
        now=t*0.1
        active=kind!="clean" and steps//4<=t<steps//2
        source=now-rng.uniform(0.01,0.07)
        if active:
            if kind=="dropout": source=None
            elif kind=="replay": source=(steps//4-1)*0.1
            elif kind=="delay": source=now-0.8
            elif kind=="reordered": source=now-(0.5 if t%2 else 0.02)
        rows.append((now,source,active))
    return rows

def trial(seed,kind,steps=160):
    rows=scenario(seed,kind,steps)
    result={}
    for policy in ("receipt","source","strict_source"):
        receipt=Watchdog()
        source_guard=SourceWatchdog(strict=policy=="strict_source")
        trace=[]
        accepted=0
        for now,source,fault in rows:
            if policy=="receipt":
                if source is not None: receipt.observe(now)
                healthy=receipt.check(now)
            else:
                if source is not None: accepted+=source_guard.observe(now,source)
                healthy=source_guard.check(now)
            trace.append((now,fault,healthy,source))
        start=steps//4;end=steps//2
        detection=next((round(t-rows[start][0],5) for t,f,h,_ in trace[start:end] if not h),None) if kind!="clean" else None
        recovery=next((round(t-rows[end][0],5) for t,f,h,_ in trace[end:] if h),None) if kind!="clean" else None
        # Fault labels refer to entire injected regime, not per-message validity.
        result[policy]={"unsafe_enabled_ticks":sum(f and h for _,f,h,_ in trace),
                        "healthy_disabled_ticks":sum(not f and not h for _,f,h,_ in trace),
                        "detection_latency_s":detection,"recovery_latency_s":recovery,
                        "fault_detected":detection is not None,
                        "recovery_observed_after_detection":detection is not None and recovery is not None,
                        "trace":trace}
    return result

def benchmark(seeds=30,steps=160):
    if seeds<1: raise ValueError("invalid seed count")
    kinds=("clean","dropout","replay","delay","reordered")
    rows=[{"seed":s,"regime":k,"metrics":trial(s,k,steps)} for k in kinds for s in range(seeds)]
    summary={}
    for k in kinds:
        summary[k]={}
        for p in ("receipt","source","strict_source"):
            group=[r["metrics"][p] for r in rows if r["regime"]==k]
            summary[k][p]={m:mean(r[m] for r in group) for m in ("unsafe_enabled_ticks","healthy_disabled_ticks","fault_detected","recovery_observed_after_detection")}
            for m in ("detection_latency_s","recovery_latency_s"):
                observed=[r[m] for r in group if r[m] is not None and (m!="recovery_latency_s" or r["fault_detected"])]
                summary[k][p][m]={"mean_detected":mean(observed) if observed else None,"observed":len(observed),"total":len(group)}
    return {"scope":"synthetic synchronized clocks, no ROS or hardware safety claim","rows":rows,"summary":summary}

def main():
    import argparse,json
    from pathlib import Path
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--seeds",type=int,default=30)
    p.add_argument("--steps",type=int,default=160)
    p.add_argument("--output",type=Path,default=Path("results/source-watchdog.json"))
    a=p.parse_args()
    result=benchmark(a.seeds,a.steps)
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
    print(json.dumps(result["summary"],indent=2))

if __name__=="__main__":main()
