"""Drop actual Gazebo IMU messages during a scheduled interval.

The controller receives only the relayed topic, never the schedule or raw stream.
"""
import argparse
import json
import time
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from sensor_msgs.msg import Imu

class Relay(Node):
    def __init__(self):
        super().__init__("crashlab_imu_relay")
        self.pub=self.create_publisher(Imu,"/crashlab/imu",qos_profile_sensor_data)
        self.create_subscription(Imu,"/crashlab/imu_raw",self.receive,qos_profile_sensor_data)
        self.start=None
        self.rows=[]
    def receive(self,msg):
        if self.pub.get_subscription_count()<1:return
        now=time.monotonic()
        if self.start is None:self.start=now
        t=now-self.start
        drop=3.0<=t<5.0
        self.rows.append({"elapsed_s":t,"dropped":drop,"stamp_sec":msg.header.stamp.sec,
                          "stamp_nanosec":msg.header.stamp.nanosec})
        if not drop:self.pub.publish(msg)

def main():
    p=argparse.ArgumentParser()
    p.add_argument("--output",type=Path,required=True)
    a=p.parse_args()
    rclpy.init();n=Relay()
    try:
        until=time.monotonic()+80
        while rclpy.ok() and time.monotonic()<until:
            rclpy.spin_once(n,timeout_sec=.1)
    except (KeyboardInterrupt,rclpy.executors.ExternalShutdownException):pass
    finally:
        a.output.parent.mkdir(parents=True,exist_ok=True)
        a.output.write_text(json.dumps({"received":len(n.rows),"dropped":sum(r["dropped"] for r in n.rows),"rows":n.rows},indent=2)+"\n")
        n.destroy_node()
        if rclpy.ok():rclpy.shutdown()
if __name__=="__main__":main()
