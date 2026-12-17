"""Sensitivity of timestamp rejection to unsynchronized clocks on recorded sampling times."""
import argparse,hashlib,json,math,urllib.request
from pathlib import Path
from .recorded_timing import ROOT,COMMIT,times_from
from .source_watchdog import SourceWatchdog

def evaluate(times,offset,drift_ppm=0,correction=0):
    if not times or not all(math.isfinite(x) for x in (offset,drift_ppm,correction)):
        raise ValueError("invalid clock scenario")
    guard=SourceWatchdog(timeout=.07,recovery_samples=3,max_age=.04,strict=True)
    rejected=disabled=0
    for t in times:
        now=t+.004
        stamp=t+offset+t*drift_ppm*1e-6-correction
        rejected+=not guard.observe(now,stamp)
        disabled+=not guard.check(now)
    return {"samples":len(times),"rejected":rejected,"disabled":disabled,
            "rejection_rate":rejected/len(times),"disabled_rate":disabled/len(times)}

def run():
    rows=[]
    for seq in (1,2,3):
        url=f"{ROOT}/{seq}-time.csv"
        with urllib.request.urlopen(url,timeout=60) as f:data=f.read(1000001)
        if len(data)>1000000:raise ValueError("input too large")
        times=times_from(data)
        for offset in (-.05,-.02,0,.02,.05):
            for drift in (0,100):
                rows.append({"sequence":seq,"input_sha256":hashlib.sha256(data).hexdigest(),
                             "offset_s":offset,"drift_ppm":drift,
                             "uncorrected":evaluate(times,offset,drift),
                             "known_offset_corrected":evaluate(times,offset,drift,offset)})
    return {"scope":"real recorded sampling times; artificial clock offsets and drift; known correction is oracle sensitivity, not clock estimator",
            "source_commit":COMMIT,"rows":rows}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--output",type=Path,default=Path("results/clock-sensitivity.json"))
    a=p.parse_args();r=run();a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(r,indent=2,allow_nan=False)+"\n")
    print(json.dumps(r,indent=2,allow_nan=False))
if __name__=="__main__":main()
