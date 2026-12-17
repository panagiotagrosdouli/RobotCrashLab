"""Require live physics, real scans, odometry and model pose before Nav2."""
import argparse
import json
import math
from pathlib import Path
import time
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rosgraph_msgs.msg import Clock
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage
from robotcrashlab.startup_probe import StartupProbe

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--output",type=Path,required=True)
    p.add_argument("--timeout",type=float,default=45.)
    a=p.parse_args()
    if not math.isfinite(a.timeout) or a.timeout<=0:raise ValueError("invalid timeout")
    rclpy.init();node=Node("crashlab_startup_probe");probe=StartupProbe()
    def clock(m):probe.observe("clock",m.clock.sec*1000000000+m.clock.nanosec)
    def odom(m):
        pos=m.pose.pose.position
        if all(math.isfinite(x) for x in (pos.x,pos.y,pos.z)):probe.observe("odom")
    def scan(m):
        if len(m.ranges)>0 and any(math.isfinite(x) and m.range_min<=x<=m.range_max for x in m.ranges):probe.observe("scan")
    def pose(m):
        if any(t.child_frame_id.split("::")[-1].split("/")[-1]=="crashbot" for t in m.transforms):probe.observe("pose")
    def tf(m):
        if any(t.header.frame_id=="odom" and t.child_frame_id=="base_link" for t in m.transforms):probe.observe("tf")
    for cls,topic,callback in [(Clock,"/clock",clock),(Odometry,"/odom",odom),(LaserScan,"/crashlab/scan_raw",scan),(TFMessage,"/model/crashbot/pose",pose),(TFMessage,"/tf",tf)]:
        node.create_subscription(cls,topic,callback,qos_profile_sensor_data)
    start=time.monotonic()
    try:
        while time.monotonic()-start<a.timeout and not probe.result()["passed"]:
            rclpy.spin_once(node,timeout_sec=.1)
        result=probe.result();result["wall_elapsed_s"]=time.monotonic()-start
        a.output.write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps(result))
        if not result["passed"]:raise SystemExit(1)
    finally:
        node.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=="__main__":main()
