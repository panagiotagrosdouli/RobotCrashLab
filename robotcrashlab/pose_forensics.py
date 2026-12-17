"""Read-only attitude/range audit of native Gazebo ROS 2 recordings."""
import argparse
import bisect
import json
import math
from pathlib import Path
import struct
from robotcrashlab.scan_forensics import MAGIC, records, string_at, scan

POSE_TOPIC="/model/crashbot/pose"
SCAN_TOPIC="/crashlab/scan_raw"

def align(off,n):
    return 4+((off-4+n-1)//n)*n

def cdr_string(data,off):
    off=align(off,4)
    n=struct.unpack_from("<I",data,off)[0];off+=4
    if n<1 or off+n>len(data) or data[off+n-1]!=0:
        raise ValueError("invalid CDR string")
    return data[off:off+n-1].decode("utf-8"),off+n

def attitude(q):
    x,y,z,w=q
    norm=math.sqrt(sum(v*v for v in q))
    if not math.isfinite(norm) or norm<1e-12:raise ValueError("invalid quaternion")
    x,y,z,w=(v/norm for v in q)
    roll=math.atan2(2*(w*x+y*z),1-2*(x*x+y*y))
    pitch=math.asin(max(-1.,min(1.,2*(w*y-z*x))))
    # Body Z projected onto world Z, independent of yaw.
    vertical=1-2*(x*x+y*y)
    tilt=math.acos(max(-1.,min(1.,vertical)))
    return dict(roll_deg=math.degrees(roll),pitch_deg=math.degrees(pitch),
                tilt_deg=math.degrees(tilt),vertical=vertical)

def decode_pose(data):
    if data[:2]!=b"\x00\x01":raise ValueError("expected little-endian CDR1")
    n=struct.unpack_from("<I",data,4)[0];off=8;out=[]
    for _ in range(n):
        off=align(off,4)
        sec,ns=struct.unpack_from("<iI",data,off);off+=8
        if ns>=1000000000:raise ValueError("invalid pose timestamp")
        frame,off=cdr_string(data,off);child,off=cdr_string(data,off)
        off=align(off,8)
        x,y,z,qx,qy,qz,qw=struct.unpack_from("<7d",data,off);off+=56
        if child.split("::")[-1].split("/")[-1]!="crashbot":continue
        if not all(math.isfinite(v) for v in (x,y,z)):raise ValueError("invalid translation")
        out.append(dict(stamp_ns=sec*1000000000+ns,frame=frame,child=child,
                        x=x,y=y,z=z,**attitude((qx,qy,qz,qw))))
    return out

def read_streams(path):
    data=Path(path).read_bytes()
    if not data.startswith(MAGIC) or not data.endswith(MAGIC):raise ValueError("invalid MCAP")
    channels={};schemas={};poses=[];scans=[]
    def consume(seq):
        for op,v in seq:
            if op==3:
                sid=struct.unpack_from("<H",v)[0];schemas[sid]=string_at(v,2)[0]
            elif op==4:
                cid,sid=struct.unpack_from("<HH",v);topic,off=string_at(v,4)
                channels[cid]=(sid,topic,string_at(v,off)[0])
            elif op==5:
                cid,_,_,_=struct.unpack_from("<HIQQ",v)
                sid,topic,encoding=channels[cid]
                if topic not in (POSE_TOPIC,SCAN_TOPIC):continue
                if encoding!="cdr":raise ValueError("unsupported encoding")
                if topic==POSE_TOPIC:
                    if schemas.get(sid) not in ("tf2_msgs/msg/TFMessage","tf2_msgs/TFMessage"):
                        raise ValueError("unexpected pose schema")
                    poses.extend(decode_pose(v[22:]))
                else:
                    if schemas.get(sid) not in ("sensor_msgs/msg/LaserScan","sensor_msgs/LaserScan"):
                        raise ValueError("unexpected scan schema")
                    scans.append(scan(v[22:]))
            elif op==6:
                compression,off=string_at(v,28)
                if compression:raise ValueError("unsupported compressed MCAP")
                size=struct.unpack_from("<Q",v,off)[0];off+=8
                if size!=len(v)-off:raise ValueError("bad chunk length")
                consume(records(v[off:]))
    consume(records(data[8:-8]))
    if not poses or not scans:raise ValueError("missing pose or raw scan stream")
    return poses,scans

def floor_range(z,vertical,sensor_z=.225):
    """Shortest continuous planar beam to a horizontal floor at z=0.
    
    Assumes sensor offset is along body Z, no beam occlusion, and exact
    model pose. A finite 360-beam scanner only approximates this minimum.
    """
    if not all(math.isfinite(v) for v in (z,vertical,sensor_z)) or not -1<=vertical<=1 or sensor_z<=0:
        raise ValueError("invalid geometry")
    height=z+sensor_z*vertical
    downward=math.sqrt(max(0.,1-vertical*vertical))
    return height/downward if height>0 and downward>1e-6 else None

def analyze(poses,scans,max_gap_ns=40000000):
    poses=sorted(poses,key=lambda p:p["stamp_ns"]);times=[p["stamp_ns"] for p in poses]
    rows=[]
    for s in scans:
        t=s["stamp_ns"];i=bisect.bisect_left(times,t)
        candidates=[poses[j] for j in (i-1,i) if 0<=j<len(poses)]
        if not candidates:continue
        p=min(candidates,key=lambda p:abs(p["stamp_ns"]-t))
        dt=abs(p["stamp_ns"]-t)
        if dt>max_gap_ns:continue
        prediction=floor_range(p["z"],p["vertical"])
        measured=s["minimum_m"]
        rows.append(dict(scan_stamp_ns=t,pose_stamp_ns=p["stamp_ns"],alignment_error_ms=dt/1e6,
                         x=p["x"],y=p["y"],z=p["z"],roll_deg=p["roll_deg"],
                         pitch_deg=p["pitch_deg"],tilt_deg=p["tilt_deg"],
                         measured_min_m=measured,predicted_floor_min_m=prediction,
                         residual_m=measured-prediction if measured is not None and prediction is not None else None))
    high=[r for r in rows if r["tilt_deg"]>=15 and r["residual_m"] is not None]
    matches=sum(abs(r["residual_m"])<=.08 for r in high)
    return dict(pose_samples=len(poses),scan_samples=len(scans),matched_samples=len(rows),
                max_tilt_deg=max(p["tilt_deg"] for p in poses),
                max_abs_pitch_deg=max(abs(p["pitch_deg"]) for p in poses),
                high_tilt_pairs=len(high),floor_consistent_pairs=matches,rows=rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mcap",type=Path);p.add_argument("--output",type=Path,required=True)
    p.add_argument("--max-tilt-deg",type=float,default=None)
    a=p.parse_args()
    report=analyze(*read_streams(a.mcap))
    report["source_file"]=a.mcap.name
    report["scope"]="simulation ground truth diagnostic; floor model is not a classifier or collision guarantee"
    report["tilt_limit_deg"]=a.max_tilt_deg
    report["passed"]=report["matched_samples"]>=10 and (a.max_tilt_deg is None or
                      (math.isfinite(a.max_tilt_deg) and a.max_tilt_deg>=0 and report["max_tilt_deg"]<=a.max_tilt_deg))
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="rows"}))
    if not report["passed"]:raise SystemExit(1)
if __name__=="__main__":main()
