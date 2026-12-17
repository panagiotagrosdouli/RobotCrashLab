"""Native ROS 2 / Gazebo closed-loop command interruption experiment."""
import argparse
import json
import math
import time
from pathlib import Path
import rclpy
from rclpy.node import Node
from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from tf2_msgs.msg import TFMessage
from rclpy.qos import qos_profile_sensor_data

class Mission(Node):
    def __init__(self):
        super().__init__("crashlab_mission")
        self.pose=None
        self.truth=None
        self.odom_count=0
        self.truth_count=0
        self.pub=self.create_publisher(Twist,"/crashlab/cmd_vel",10)
        self.create_subscription(Odometry,"/crashlab/odom",self.odom,qos_profile_sensor_data)
        self.create_subscription(TFMessage,"/model/crashbot/pose",self.gt,qos_profile_sensor_data)
    def odom(self,msg):
        p=msg.pose.pose.position
        self.pose=(p.x,p.y)
        self.odom_count+=1
    def gt(self,msg):
        for t in msg.transforms:
            if t.child_frame_id.split("::")[-1].split("/")[-1]=="crashbot":
                p=t.transform.translation
                self.truth=(p.x,p.y)
                self.truth_count+=1
    def cmd(self,v):
        msg=Twist();msg.linear.x=v;self.pub.publish(msg)

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--policy",choices=["abort","recover"],required=True)
    ap.add_argument("--output",type=Path,required=True)
    a=ap.parse_args()
    rclpy.init();n=Mission()
    rows=[];reason="readiness_timeout";start=None;truth_start=None
    try:
        until=time.monotonic()+35
        while time.monotonic()<until and (n.pose is None or n.truth is None or n.pub.get_subscription_count()<1):
            rclpy.spin_once(n,timeout_sec=.1)
        if n.pose is not None and n.truth is not None and n.pub.get_subscription_count()>0:
            start=n.pose;truth_start=n.truth;begin=time.monotonic()
            reason="mission_timeout"
            while time.monotonic()-begin<30:
                rclpy.spin_once(n,timeout_sec=.03)
                t=time.monotonic()-begin
                dx=n.pose[0]-start[0]
                fault=2<=t<4
                command=0. if fault or (a.policy=="abort" and t>=2) else .25
                n.cmd(command)
                rows.append(dict(wall_s=t,odom_x=n.pose[0],odom_y=n.pose[1],truth_x=n.truth[0],truth_y=n.truth[1],command=command,fault=fault))
                if a.policy=="abort" and t>=5:
                    reason="intentional_abort";break
                if dx>=1.2 and t>=4:
                    reason="goal_reached";break
                time.sleep(.025)
        for _ in range(20):
            n.cmd(0.);rclpy.spin_once(n,timeout_sec=.03);time.sleep(.025)
        odom_dx=n.pose[0]-start[0] if start else None
        truth_dx=n.truth[0]-truth_start[0] if truth_start else None
        zero_fault=sum(r["fault"] and r["command"]==0 for r in rows)
        passed=(n.odom_count>10 and n.truth_count>10 and zero_fault>10 and
                ((a.policy=="recover" and reason=="goal_reached" and truth_dx is not None and 1.0<=truth_dx<=1.6) or
                 (a.policy=="abort" and reason=="intentional_abort" and truth_dx is not None and .15<=truth_dx<.9)))
        result=dict(policy=a.policy,reason=reason,passed=passed,odom_dx=odom_dx,truth_dx=truth_dx,odom_count=n.odom_count,truth_count=n.truth_count,zero_fault_samples=zero_fault,trace=rows)
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps({k:v for k,v in result.items() if k!="trace"}))
        if not passed: raise SystemExit(1)
    finally:
        n.cmd(0.);n.destroy_node();rclpy.shutdown()

if __name__=="__main__":main()
