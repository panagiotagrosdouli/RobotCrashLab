"""Closed-loop native ROS 2 mission using only relayed IMU freshness."""
import argparse
import json
import math
import time
from pathlib import Path
import rclpy
from sensor_msgs.msg import Imu
from rclpy.qos import qos_profile_sensor_data
from mission import Mission
from robotcrashlab.watchdog import Watchdog

class SensorMission(Mission):
    def __init__(self):
        super().__init__()
        self.watchdog=Watchdog()
        self.imu_count=0
        self.create_subscription(Imu,"/crashlab/imu",self.imu,qos_profile_sensor_data)
    def imu(self,msg):
        if all(math.isfinite(v) for v in (msg.linear_acceleration.x,msg.linear_acceleration.y,msg.linear_acceleration.z,msg.angular_velocity.z)):
            self.watchdog.observe(time.monotonic())
            self.imu_count+=1

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--policy",choices=["abort","recover"],required=True)
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    rclpy.init();n=SensorMission()
    reason="readiness_timeout";rows=[];start=None;truth_start=None
    seen_stale=False;seen_resume=False;abort_latched=False
    try:
        until=time.monotonic()+40
        while time.monotonic()<until:
            rclpy.spin_once(n,timeout_sec=.05)
            if n.pose is not None and n.truth is not None and n.watchdog.check(time.monotonic()) and n.pub.get_subscription_count():break
        else:until=None
        if until is not None:
            start=n.pose;truth_start=n.truth;begin=time.monotonic()
            reason="mission_timeout"
            while time.monotonic()-begin<35:
                # Drain callbacks rather than sleeping at the sensor rate.
                for _ in range(8):rclpy.spin_once(n,timeout_sec=.002)
                now=time.monotonic();t=now-begin
                healthy=n.watchdog.check(now)
                if not healthy:
                    seen_stale=True
                    if a.policy=="abort":abort_latched=True
                elif seen_stale:seen_resume=True
                v=.23 if healthy and not abort_latched else 0.
                n.cmd(v)
                dx=n.pose[0]-start[0]
                rows.append(dict(wall_s=t,odom_x=n.pose[0],odom_y=n.pose[1],truth_x=n.truth[0],truth_y=n.truth[1],imu_healthy=healthy,imu_age_s=now-n.watchdog.last if n.watchdog.last is not None else None,cmd_v=v,imu_count=n.imu_count))
                if abort_latched and seen_resume:
                    reason="intentional_abort";break
                if dx>=1.5 and seen_resume:
                    reason="goal_reached";break
                time.sleep(.025)
        for _ in range(20):
            n.cmd(0.);rclpy.spin_once(n,timeout_sec=.02);time.sleep(.025)
        truth_dx=n.truth[0]-truth_start[0] if truth_start else None
        stopped=sum(not r["imu_healthy"] and r["cmd_v"]==0 for r in rows)
        passed=(n.imu_count>20 and seen_stale and seen_resume and stopped>10 and truth_dx is not None and
               ((a.policy=="abort" and reason=="intentional_abort" and .1<truth_dx<1.2) or
                (a.policy=="recover" and reason=="goal_reached" and 1.25<truth_dx<1.9)))
        result=dict(policy=a.policy,reason=reason,passed=passed,truth_dx=truth_dx,imu_count=n.imu_count,
                    stale_detected=seen_stale,stream_resumed=seen_resume,stopped_samples=stopped,trace=rows)
        a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2)+"\n")
        print(json.dumps({k:v for k,v in result.items() if k!="trace"}))
        if not passed:raise SystemExit(1)
    finally:
        n.cmd(0.);n.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
