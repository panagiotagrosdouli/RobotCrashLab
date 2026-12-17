"""Replay synthetic message faults against recorded mobile-robot sample times."""
import argparse,hashlib,json,math,urllib.request
from pathlib import Path
from statistics import median
from .watchdog import Watchdog
from .source_watchdog import SourceWatchdog

COMMIT="b45da3bc7ab623fdef6e01247021daebf7983f29"
ROOT=f"https://raw.githubusercontent.com/AaltoML/magnetic-data/{COMMIT}/data/invensense"

def times_from(data):
    t=[float(x) for x in data.decode().splitlines() if x.strip()]
    if len(t)<40 or any(not math.isfinite(x) for x in t) or any(b<=a for a,b in zip(t,t[1:])):
        raise ValueError("invalid recorded timestamps")
    return [x-t[0] for x in t]

def replay(times,kind):
    if kind not in ("clean","dropout","replay","mixed"):raise ValueError("unknown fault")
    start=len(times)//4;end=len(times)//2
    result={}
    for policy in ("receipt","source","strict"):
        receipt=Watchdog(timeout=.07,recovery_samples=3)
        source=SourceWatchdog(timeout=.07,recovery_samples=3,max_age=.04,strict=policy=="strict")
        trace=[]
        for i,t in enumerate(times):
            now=t+.004
            fault=kind!="clean" and start<=i<end
            stamp=t
            if fault:
                if kind=="dropout":stamp=None
                elif kind=="replay":stamp=times[start-1]
                elif kind=="mixed" and i%2:stamp=t-.2
            if policy=="receipt":
                if stamp is not None:receipt.observe(now)
                healthy=receipt.check(now)
            else:
                if stamp is not None:source.observe(now,stamp)
                healthy=source.check(now)
            trace.append((t,fault,healthy))
        detection=next((t-times[start] for t,f,h in trace[start:end] if not h),None) if kind!="clean" else None
        recovery=next((t-times[end] for t,f,h in trace[end:] if h),None) if detection is not None else None
        result[policy]={"enabled_fault_slots":sum(f and h for _,f,h in trace),
                        "disabled_clean_slots":sum(not f and not h for _,f,h in trace),
                        "detection_s":detection,"recovery_after_detection_s":recovery}
    return result

def run(sequences):
    rows=[]
    for seq in sequences:
        url=f"{ROOT}/{seq}-time.csv"
        with urllib.request.urlopen(url,timeout=60) as response:data=response.read(1_000_001)
        if len(data)>1_000_000:raise ValueError("unexpected file size")
        times=times_from(data)
        rows.append({"sequence":seq,"input_url":url,"sha256":hashlib.sha256(data).hexdigest(),
                     "samples":len(times),"median_interval_s":median(b-a for a,b in zip(times,times[1:])),
                     "duration_s":times[-1],"metrics":{k:replay(times,k) for k in ("clean","dropout","replay","mixed")}})
    return {"scope":"recorded sample times; synthetic arrival/fault schedule, not recorded network failures or closed-loop recovery",
            "source_commit":COMMIT,"rows":rows}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--sequences",type=int,nargs="+",default=[1,2,3])
    p.add_argument("--output",type=Path,default=Path("results/recorded-timing.json"))
    a=p.parse_args();r=run(a.sequences);a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n");print(json.dumps(r,indent=2,allow_nan=False))
if __name__=="__main__":main()
