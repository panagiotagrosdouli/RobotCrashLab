"""Independent artifact acceptance checks; no invented or missing results pass."""
import argparse
import hashlib
import json
import math
from pathlib import Path
import yaml

def load(path):
    if not path.is_file():raise ValueError(f"missing {path.name}")
    return json.loads(path.read_text())

def counts(folder):
    meta=folder/"bag"/"metadata.yaml"
    if not meta.is_file():raise ValueError("missing finalized bag metadata")
    data=yaml.safe_load(meta.read_text())["rosbag2_bagfile_information"]
    result={row["topic_metadata"]["name"]:int(row["message_count"]) for row in data["topics_with_message_count"]}
    if not data.get("relative_file_paths"):raise ValueError("bag has no storage files")
    for p in data["relative_file_paths"]:
        file=folder/"bag"/p
        if not file.is_file() or file.stat().st_size==0:raise ValueError(f"missing storage file {p}")
    return result

def require_topics(c,topics):
    missing=[t for t in topics if c.get(t,0)<1]
    if missing:raise ValueError(f"no recorded messages on {missing}")

def verify(kind,folder,mode):
    mission=load(folder/"mission.json")
    c=counts(folder)
    if mission.get("passed") is not True:raise ValueError("mission acceptance failed")
    if kind=="sensor":
        require_topics(c,["/crashlab/imu_raw","/crashlab/imu","/crashlab/cmd_vel","/crashlab/odom","/model/crashbot/pose"])
        relay=load(folder/"relay.json")
        if relay["dropped"]<=10 or relay["received"]-relay["dropped"]<=20:raise ValueError("insufficient actual relay drops/forwards")
        if not mission["stale_detected"] or not mission["stream_resumed"] or mission["stopped_samples"]<=10:raise ValueError("watchdog transition gate failed")
    else:
        require_topics(c,["/clock","/crashlab/scan_raw","/scan","/odom","/map","/tf","/tf_static","/cmd_vel","/crashlab/cmd_vel","/model/crashbot/pose","/crashlab/lidar_healthy"])
        if mission["status"]!=4 or mission.get("error") not in (0,None):raise ValueError("Nav2 action failed")
        if not 1.2<=mission["truth_displacement_m"]<=2.1 or not 0<=mission["map_goal_error_m"]<=.23:raise ValueError("motion acceptance failed")
        world=folder/"world_variant.txt"
        if world.is_file() and world.read_text().strip()=="stable":
            attitude=load(folder/"attitude_audit.json")
            if attitude.get("passed") is not True or attitude.get("tilt_limit_deg")!=5 or not 0<=attitude["max_tilt_deg"]<=5:
                raise ValueError("stable world attitude acceptance failed")
        gate=load(folder/"gate.json")
        if mode=="fault":
            if gate["dropped"]<=5 or not mission["stale_seen"] or not mission["resumed"]:raise ValueError("fault not observed")
            stale=[r for r in gate["rows"] if not r["healthy"]]
            if len(stale)<=5 or any(r["output_v"]!=0 or r["output_w"]!=0 for r in stale):raise ValueError("unsafe command during stale interval")
            if not any(r["healthy"] and r["dropped"]>5 and abs(r["output_v"])>.02 for r in gate["rows"]):raise ValueError("no resumed motion")
        elif gate["dropped"]!=0:raise ValueError("clean run injected drops")
        vid=load(folder/"video_metadata.json")
        if not any(s.get("codec_type")=="video" for s in vid["streams"]):raise ValueError("no video stream")
        if float(vid["format"]["duration"])<2:raise ValueError("recording too short")
        if not (folder/"mission.mp4").is_file() or (folder/"mission.mp4").stat().st_size<1000:raise ValueError("missing recording")
        if not (folder/"map.pgm").is_file() or not (folder/"report.html").is_file():raise ValueError("missing map or report")
    return c

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("kind",choices=["sensor","navigation"]);p.add_argument("folder",type=Path);p.add_argument("--mode",choices=["clean","fault"],default="fault");a=p.parse_args()
    receipt={"kind":a.kind,"mode":a.mode,"passed":False}
    try:
        receipt["bag_topic_counts"]=verify(a.kind,a.folder,a.mode)
        receipt["passed"]=True
    except (ValueError,KeyError,TypeError,OSError) as exc:receipt["reason"]=str(exc)
    receipt["sha256"]={}
    for name in ("mission.json","gate.json","relay.json","mission.mp4","map.pgm","report.html","bag/metadata.yaml","attitude_audit.json","world.sdf","world_variant.txt"):
        pth=a.folder/name
        if pth.is_file():
            h=hashlib.sha256()
            with pth.open("rb") as f:
                for block in iter(lambda:f.read(1024*1024),b""):h.update(block)
            receipt["sha256"][name]=h.hexdigest()
    (a.folder/"evidence_receipt.json").write_text(json.dumps(receipt,indent=2)+"\n")
    print(json.dumps(receipt))
    if not receipt["passed"]:raise SystemExit(1)
if __name__=="__main__":main()
