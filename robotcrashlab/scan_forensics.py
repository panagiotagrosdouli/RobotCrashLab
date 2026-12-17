"""Read uncompressed ROS 2 MCAP LaserScan messages without a ROS installation.

Restricted to little-endian ROS CDR1 and uncompressed MCAP chunks. Unsupported
formats fail explicitly. This is a read-only measurement audit, not a sensor
filter: close returns may represent genuine obstacles.
"""
import argparse
import collections
import json
import math
from pathlib import Path
import statistics
import struct

MAGIC=b"\x89MCAP0\r\n"
TOPICS={"/scan","/crashlab/scan_raw"}

def records(data):
    i=0
    while i<len(data):
        if i+9>len(data):raise ValueError("truncated MCAP record header")
        op,n=struct.unpack_from("<BQ",data,i);i+=9
        if n>len(data)-i:raise ValueError("truncated MCAP record")
        yield op,data[i:i+n]
        i+=n

def string_at(data,off):
    n=struct.unpack_from("<I",data,off)[0];off+=4
    if n>len(data)-off:raise ValueError("truncated MCAP string")
    return data[off:off+n].decode("utf-8"),off+n

def scan(data):
    if data[:2]!=b"\x00\x01":raise ValueError("only little-endian CDR1 supported")
    sec,ns,n=struct.unpack_from("<iII",data,4)
    if n<1 or ns>=1000000000 or 16+n>len(data) or data[16+n-1]!=0:
        raise ValueError("invalid LaserScan header")
    frame=data[16:16+n-1].decode("utf-8")
    off=4+((12+n+3)//4)*4
    amin,amax,ainc,tinc,st,rmin,rmax,num=struct.unpack_from("<7fI",data,off)
    off+=32
    if num>(len(data)-off)//4:raise ValueError("truncated ranges")
    ranges=struct.unpack_from(f"<{num}f",data,off)
    off+=4*num
    count=struct.unpack_from("<I",data,off)[0]
    if count>(len(data)-off-4)//4:raise ValueError("truncated intensities")
    finite=[r for r in ranges if math.isfinite(r)]
    valid=[r for r in finite if rmin<=r<=rmax]
    return dict(stamp_ns=sec*1000000000+ns,frame=frame,beam_count=num,
                range_min_m=rmin,range_max_m=rmax,finite_count=len(finite),
                valid_count=len(valid),nan_count=sum(math.isnan(r) for r in ranges),
                inf_count=sum(math.isinf(r) for r in ranges),
                below_0_5m=sum(r<.5 for r in valid),
                minimum_m=min(valid,default=None),
                median_m=statistics.median(valid) if valid else None)

def read_bag(path):
    data=Path(path).read_bytes()
    if not data.startswith(MAGIC) or not data.endswith(MAGIC):raise ValueError("bad MCAP magic")
    channels={};schemas={};streams={topic:[] for topic in sorted(TOPICS)}
    def consume(seq):
        for op,v in seq:
            if op==3:
                sid=struct.unpack_from("<H",v)[0];name,_=string_at(v,2);schemas[sid]=name
            elif op==4:
                cid,sid=struct.unpack_from("<HH",v);topic,off=string_at(v,4);encoding,_=string_at(v,off)
                channels[cid]=(sid,topic,encoding)
            elif op==5:
                cid,seqnum,logtime,pubtime=struct.unpack_from("<HIQQ",v)
                sid,topic,encoding=channels[cid]
                if topic not in TOPICS:continue
                if encoding!="cdr" or schemas.get(sid) not in ("sensor_msgs/msg/LaserScan","sensor_msgs/LaserScan"):
                    raise ValueError("unexpected LaserScan encoding/schema")
                item=scan(v[22:]);item["bag_log_time_ns"]=logtime
                streams[topic].append(item)
            elif op==6:
                compression,off=string_at(v,28)
                if compression:raise ValueError(f"unsupported MCAP compression: {compression}")
                size=struct.unpack_from("<Q",v,off)[0];off+=8
                if size!=len(v)-off:raise ValueError("invalid MCAP chunk length")
                consume(records(v[off:]))
    consume(records(data[8:-8]))
    if any(not s for s in streams.values()):raise ValueError("missing raw or relayed scan stream")
    return streams

def summarize(streams):
    raw=streams["/crashlab/scan_raw"];relay=streams["/scan"]
    def counts(rows):
        gaps=[{"previous_stamp_ns":a["stamp_ns"],"next_stamp_ns":b["stamp_ns"],
               "gap_s":(b["stamp_ns"]-a["stamp_ns"])/1e9}
              for a,b in zip(rows,rows[1:]) if b["stamp_ns"]-a["stamp_ns"]>250000000]
        return dict(messages=len(rows),gaps=gaps,
                    nonmonotonic=sum(b["stamp_ns"]<=a["stamp_ns"] for a,b in zip(rows,rows[1:])))
    c=counts(relay);r=counts(raw)
    windows=[]
    for gap in c["gaps"]:
        a=gap["previous_stamp_ns"];b=gap["next_stamp_ns"]
        windows.append(dict(**gap,raw_during_gap=[row for row in raw if a<row["stamp_ns"]<b],
                            relay_before=next(row for row in relay if row["stamp_ns"]==a),
                            relay_after=next(row for row in relay if row["stamp_ns"]==b)))
    return dict(scope="raw recorded geometry; no cause or obstacle validity inferred",
                raw=r,relay=c,raw_stamps_missing_from_relay=len(set(x["stamp_ns"] for x in raw)-set(x["stamp_ns"] for x in relay)),
                gap_windows=windows)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mcap",type=Path);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();streams=read_bag(a.mcap);report=summarize(streams)
    report["source_file"]=a.mcap.name
    a.output.parent.mkdir(parents=True,exist_ok=True)
    a.output.write_text(json.dumps(report,indent=2)+"\n")
    print(json.dumps({k:v for k,v in report.items() if k!="gap_windows"}))
    for w in report["gap_windows"]:
        print(json.dumps({"gap_s":w["gap_s"],"before_minimum_m":w["relay_before"]["minimum_m"],
                          "after_minimum_m":w["relay_after"]["minimum_m"],
                          "raw_packets_during_gap":len(w["raw_during_gap"])}))
if __name__=="__main__":main()
