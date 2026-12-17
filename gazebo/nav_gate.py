"""LiDAR relay and independent command watchdog. Gazebo-only experiment."""
import argparse
import json
import time
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import LaserScan
from geometry_msgs.msg import Twist
from std_msgs.msg import Bool
from robotcrashlab.watchdog import Watchdog

class Gate(Node):
    def __init__(self,inject):
        super().__init__("crashlab_lidar_gate")
        self.inject=inject; self.started=None; self.raw=0; self.dropped=0; self.forwarded=0
        self.last_cmd=None;self.cmd=Twist();self.w=Watchdog(timeout=.45,recovery_samples=3)
        self.rows=[]
        self.scan_pub=self.create_publisher(LaserScan,"/scan",qos_profile_sensor_data)
        self.cmd_pub=self.create_publisher(Twist,"/crashlab/cmd_vel",10)
        self.state_pub=self.create_publisher(Bool,"/crashlab/lidar_healthy",10)
        self.create_subscription(LaserScan,"/crashlab/scan_raw",self.scan,qos_profile_sensor_data)
        self.create_subscription(Twist,"/cmd_vel",self.command,10)
        self.create_timer(.05,self.tick)
    def command(self,msg):
        now=time.monotonic()
        if self.started is None and (abs(msg.linear.x)>.03 or abs(msg.angular.z)>.1):
            self.started=now
        self.last_cmd=now; self.cmd=msg
    def scan(self,msg):
        now=time.monotonic();self.raw+=1
        elapsed=now-self.started if self.started is not None else -1.
        if self.inject and 1.5<=elapsed<3.5:
            self.dropped+=1;return
        msg.header.frame_id="laser"
        self.scan_pub.publish(msg);self.forwarded+=1;self.w.observe(now)
    def tick(self):
        now=time.monotonic();healthy=self.w.check(now)
        fresh=self.last_cmd is not None and now-self.last_cmd<.5
        out=self.cmd if healthy and fresh else Twist()
        self.cmd_pub.publish(out)
        s=Bool();s.data=healthy;self.state_pub.publish(s)
        if self.started is not None:
            self.rows.append(dict(t=now-self.started,healthy=healthy,cmd_fresh=fresh,
              requested_v=self.cmd.linear.x,requested_w=self.cmd.angular.z,output_v=out.linear.x,
              output_w=out.angular.z,raw=self.raw,dropped=self.dropped,forwarded=self.forwarded))
def main():
    p=argparse.ArgumentParser();p.add_argument("--inject",action="store_true");p.add_argument("--output",type=Path,required=True);a=p.parse_args()
    rclpy.init();n=Gate(a.inject)
    try:rclpy.spin(n)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
    finally:
        a.output.write_text(json.dumps(dict(raw=n.raw,dropped=n.dropped,forwarded=n.forwarded,rows=n.rows),indent=2)+"\n")
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=="__main__":main()
