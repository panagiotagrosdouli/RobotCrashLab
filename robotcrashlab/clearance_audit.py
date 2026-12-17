"""Retrospective ground-truth planar clearance for the static CrashBot world.

This is sampled conservative footprint geometry, NOT contact telemetry.
The map, odometry and controller are not used to calculate obstacle positions.
"""
import argparse
import json
import math
from pathlib import Path
import xml.etree.ElementTree as ET
from robotcrashlab.pose_forensics import read_streams

def pose(node):
    values=[float(v) for v in node.findtext("pose","0 0 0 0 0 0").split()]
    if len(values)!=6 or not all(math.isfinite(v) for v in values):
        raise ValueError("invalid pose")
    if any(abs(v)>1e-8 for v in values[3:5]):
        raise ValueError("only planar static box poses supported")
    return values

def compose(a,b):
    x,y,z,_,_,yaw=a;u,v,h,_,_,angle=b
    return (x+u*math.cos(yaw)-v*math.sin(yaw),y+u*math.sin(yaw)+v*math.cos(yaw),z+h,0.,0.,yaw+angle)

def load_obstacles(path):
    world=ET.parse(path).getroot().find("world")
    if world is None:raise ValueError("expected SDF world")
    obstacles=[]
    for model in world.findall("model"):
        if model.get("name")=="floor":continue
        if model.findtext("static","false").strip().lower() not in ("true","1"):continue
        for link in model.findall("link"):
            for collision in link.findall("collision"):
                if collision.find("pose") is not None and collision.find("pose").get("relative_to"):
                    raise ValueError("relative collision pose unsupported")
                box=collision.findtext("geometry/box/size")
                if box is None:raise ValueError("non-box static obstacle unsupported")
                sx,sy,sz=map(float,box.split())
                if min(sx,sy,sz)<=0 or not all(math.isfinite(v) for v in (sx,sy,sz)):raise ValueError("bad box")
                x,y,z,_,_,yaw=compose(compose(pose(model),pose(link)),pose(collision))
                obstacles.append(dict(name=f"{model.get('name')}/{link.get('name')}/{collision.get('name')}",
                                      x=x,y=y,yaw=yaw,hx=sx/2,hy=sy/2))
    if not obstacles:raise ValueError("no static box obstacles")
    return obstacles

def clearance(x,y,box,radius):
    dx=x-box["x"];dy=y-box["y"];a=box["yaw"]
    u=math.cos(a)*dx+math.sin(a)*dy
    v=-math.sin(a)*dx+math.cos(a)*dy
    qx=abs(u)-box["hx"];qy=abs(v)-box["hy"]
    signed=math.hypot(max(qx,0.),max(qy,0.))+min(max(qx,qy),0.)
    return signed-radius

def audit(poses,obstacles,radius=.23):
    if not math.isfinite(radius) or radius<=0:raise ValueError("invalid radius")
    if not poses or not obstacles:raise ValueError("missing poses or obstacle geometry")
    rows=[]
    for p in sorted(poses,key=lambda p:p["stamp_ns"]):
        if not all(math.isfinite(p[k]) for k in ("x","y")):raise ValueError("invalid ground truth")
        d,name=min((clearance(p["x"],p["y"],b,radius),b["name"]) for b in obstacles)
        rows.append(dict(stamp_ns=p["stamp_ns"],x=p["x"],y=p["y"],clearance_m=d,nearest_obstacle=name))
    gaps=[(b["stamp_ns"]-a["stamp_ns"])/1e9 for a,b in zip(rows,rows[1:])]
    worst=min(rows,key=lambda r:r["clearance_m"])
    return dict(scope="sampled planar static-box clearance using conservative circular footprint; not contact or swept collision evidence",
                footprint_radius_m=radius,pose_samples=len(rows),max_sample_gap_s=max(gaps,default=None),
                min_clearance_m=worst["clearance_m"],nearest_obstacle_at_minimum=worst["nearest_obstacle"],
                overlap_samples=sum(r["clearance_m"]<=0 for r in rows),
                positive_sampled_clearance=worst["clearance_m"]>0,
                obstacles=obstacles,rows=rows)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("mcap",type=Path);p.add_argument("world",type=Path)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    poses,_=read_streams(a.mcap)
    result=audit(poses,load_obstacles(a.world))
    result["source_bag"]=a.mcap.name;result["source_world"]=a.world.name
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps({k:v for k,v in result.items() if k not in ("rows","obstacles")}))
    if result["pose_samples"]<10 or not result["positive_sampled_clearance"]:raise SystemExit(1)
if __name__=="__main__":main()
