"""Offline integrity and telemetry audit of a published native demo directory."""
import argparse,hashlib,json,math,re
from pathlib import Path

REQUIRED={"mission.mp4","mission.json","gate.json","map.pgm","report.html","evidence_receipt.json","video_metadata.json"}

def digest(path):
    h=hashlib.sha256()
    with path.open("rb") as f:
        for chunk in iter(lambda:f.read(1024*1024),b""):h.update(chunk)
    return h.hexdigest()

def audit(directory):
    root=Path(directory).resolve()
    entries={}
    for line in (root/"SHA256SUMS").read_text().splitlines():
        if not line.strip():continue
        match=re.fullmatch(r"([0-9a-f]{64})  ([^/\\]+)",line)
        if not match:raise ValueError("invalid or unsafe manifest entry")
        expected,name=match.groups()
        if name in entries or name in (".",".."):raise ValueError("duplicate or unsafe filename")
        path=root/name
        if path.is_symlink() or not path.is_file():raise ValueError("missing or unsafe evidence file: "+name)
        actual=digest(path)
        entries[name]={"expected":expected,"actual":actual,"match":actual==expected}
    missing=sorted(REQUIRED-set(entries))
    if missing or not all(v["match"] for v in entries.values()):
        raise ValueError("manifest integrity failure: "+str(missing))
    mission=json.loads((root/"mission.json").read_text())
    receipt=json.loads((root/"evidence_receipt.json").read_text())
    for name,value in receipt.get("sha256",{}).items():
        if name in entries and value!=entries[name]["actual"]:
            raise ValueError("receipt digest mismatch: "+name)
    trace=mission.get("trace")
    if not isinstance(trace,list) or not trace:raise ValueError("missing mission trace")
    times=[]
    truth=[]
    for row in trace:
        t=row.get("t")
        if type(t) not in (int,float) or not math.isfinite(t):raise ValueError("invalid trace timestamp")
        times.append(t)
        point=row.get("truth")
        if isinstance(point,list) and len(point)>=2 and all(type(v) in (int,float) and math.isfinite(v) for v in point[:2]):
            truth.append(tuple(point[:2]))
    if any(b<a for a,b in zip(times,times[1:])):raise ValueError("nonmonotonic trace")
    if type(mission.get("passed")) is not bool or type(receipt.get("passed")) is not bool:
        raise ValueError("missing acceptance flags")
    outcome="passed" if mission["passed"] and receipt["passed"] else "failed_or_incomplete"
    return {"scope":"published file hashes and sampled telemetry only; no bag replay or video decoding",
            "integrity_passed":True,"mission_outcome":outcome,"mission_passed":mission["passed"],
            "receipt_passed":receipt["passed"],"nav2_status":mission.get("status"),"nav2_error":mission.get("error"),
            "trace_samples":len(trace),"trace_duration_s":times[-1]-times[0],
            "truth_samples":len(truth),
            "sampled_truth_displacement_m":math.dist(truth[0],truth[-1]) if truth else None,
            "reported_truth_displacement_m":mission.get("truth_displacement_m"),
            "receipt_files_not_published":sorted(set(receipt.get("sha256",{}))-set(entries)),
            "files":entries}

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("directory",type=Path);p.add_argument("--output",type=Path)
    a=p.parse_args();result=audit(a.directory);payload=json.dumps(result,indent=2,allow_nan=False)+"\n"
    if a.output:a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(payload)
    print(payload,end="")
if __name__=="__main__":main()
