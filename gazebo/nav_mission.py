"""Send a real NavigateToPose action and independently evaluate Gazebo motion."""
import argparse
import json
import math
import time
from pathlib import Path
import rclpy
from rclpy.node import Node
from rclpy.action import ActionClient
from rclpy.qos import qos_profile_sensor_data, QoSProfile, DurabilityPolicy, ReliabilityPolicy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid, Odometry
from nav2_msgs.action import NavigateToPose
from lifecycle_msgs.srv import GetState
from action_msgs.msg import GoalStatus
from sensor_msgs.msg import LaserScan
from tf2_msgs.msg import TFMessage
from std_msgs.msg import Bool
from tf2_ros import Buffer, TransformListener
from rclpy.time import Time
from robotcrashlab.nav_retry import retryable, can_resume, should_pause
from robotcrashlab.map_diagnostics import cell_at, evaluate

class Observer(Node):
    def __init__(self):
        super().__init__("crashlab_nav_mission",parameter_overrides=[rclpy.parameter.Parameter("use_sim_time",value=True)])
        self.map=None;self.truth=None;self.odom=None;self.scans=0;self.healthy=None
        self.trace=[];self.feedback_count=0;self.last_scan=None
        self.costmap=None;self.snapshots=[]
        self.create_subscription(OccupancyGrid,"/global_costmap/costmap",self.on_costmap,10)
        self.buffer=Buffer();self.listener=TransformListener(self.buffer,self)
        self.create_subscription(OccupancyGrid,"/map",self.on_map,QoSProfile(depth=1,durability=DurabilityPolicy.TRANSIENT_LOCAL,reliability=ReliabilityPolicy.RELIABLE))
        self.create_subscription(Odometry,"/odom",self.on_odom,qos_profile_sensor_data)
        self.create_subscription(LaserScan,"/scan",self.on_scan,qos_profile_sensor_data)
        self.create_subscription(TFMessage,"/model/crashbot/pose",self.on_truth,qos_profile_sensor_data)
        self.create_subscription(Bool,"/crashlab/lidar_healthy",self.on_health,10)
        self.action=ActionClient(self,NavigateToPose,"/navigate_to_pose")
        self.lifecycle={name:self.create_client(GetState,f"/{name}/get_state") for name in ("bt_navigator","controller_server","planner_server")}
    def stack_active(self):
        for client in self.lifecycle.values():
            if not client.service_is_ready():return False
            future=client.call_async(GetState.Request())
            rclpy.spin_until_future_complete(self,future,timeout_sec=.4)
            if not future.done() or future.result() is None or future.result().current_state.label!="active":return False
        return True
    def on_map(self,m):self.map=m
    def on_costmap(self,m):self.costmap=m
    def snapshot(self,label,folder,target,t):
        loc=self.localization()
        entry=dict(label=label,t=t,target_map_xy=target,pose_map_xy=[loc.translation.x,loc.translation.y] if loc else None)
        folder.mkdir(parents=True,exist_ok=True)
        for kind,msg in (("slam",self.map),("global_costmap",self.costmap)):
            if msg is None:continue
            meta=dict(width=msg.info.width,height=msg.info.height,resolution=msg.info.resolution,origin=[msg.info.origin.position.x,msg.info.origin.position.y],frame=msg.header.frame_id,stamp_sec=msg.header.stamp.sec,stamp_nanosec=msg.header.stamp.nanosec,origin_orientation=[msg.info.origin.orientation.x,msg.info.origin.orientation.y,msg.info.origin.orientation.z,msg.info.origin.orientation.w])
            (folder/f"{label}_{kind}.json").write_text(json.dumps(dict(metadata=meta,occupancy=list(msg.data))))
            if kind=="slam" and loc and meta["frame"]=="map" and abs(meta["origin_orientation"][2])<1e-6 and abs(abs(meta["origin_orientation"][3])-1)<1e-6:
                grid=[[205 if v<0 else round(254*(1-v/100)) for v in msg.data[y*msg.info.width:(y+1)*msg.info.width]] for y in range(msg.info.height)]
                entry["connectivity"]=evaluate(grid,meta["resolution"],cell_at(entry["pose_map_xy"],meta),cell_at(target,meta),.23)
        self.snapshots.append(entry)
    def on_odom(self,m):
        p=m.pose.pose.position;self.odom=(p.x,p.y)
    def on_scan(self,m):self.scans+=1;self.last_scan=time.monotonic()
    def on_truth(self,m):
        for t in m.transforms:
            if t.child_frame_id.split("::")[-1].split("/")[-1]=="crashbot":
                p=t.transform.translation;self.truth=(p.x,p.y)
    def on_health(self,m):self.healthy=m.data
    def feedback(self,m):self.feedback_count+=1
    def localization(self):
        try:return self.buffer.lookup_transform("map","base_link",Time()).transform
        except Exception:return None
    def record(self,t):
        loc=self.localization()
        self.trace.append(dict(t=t,truth=self.truth,odom=self.odom,healthy=self.healthy,scans=self.scans,
                               map_xy=[loc.translation.x,loc.translation.y] if loc else None))
def main():
    p=argparse.ArgumentParser();p.add_argument("--output",type=Path,required=True);p.add_argument("--inject",action="store_true");p.add_argument("--slam-variant",choices=["scan_matching","odometry_only"],default="scan_matching");p.add_argument("--world-variant",choices=["stable","legacy"],default="stable");a=p.parse_args()
    rclpy.init();n=Observer();reason="readiness_timeout";start=None;target=None;status=None;error=None;error_msg=None;handle=None;attempts=[]
    try:
        until=time.monotonic()+120
        while time.monotonic()<until:
            rclpy.spin_once(n,timeout_sec=.05)
            if (n.map is not None and n.odom is not None and n.truth is not None and n.scans>=5 and
                n.healthy is True and n.action.server_is_ready() and n.localization() is not None and n.stack_active()):
                break
        else:until=None
        if until is not None:
            loc=n.localization();start=n.truth
            q=loc.rotation;yaw=math.atan2(2*(q.w*q.z+q.x*q.y),1-2*(q.y*q.y+q.z*q.z))
            target=(loc.translation.x+1.6*math.cos(yaw),loc.translation.y+1.6*math.sin(yaw))
            goal=NavigateToPose.Goal();goal.pose.header.frame_id="map";goal.pose.header.stamp=n.get_clock().now().to_msg()
            goal.pose.pose.position.x=target[0];goal.pose.pose.position.y=target[1];goal.pose.pose.orientation=q
            begin=time.monotonic()
            deadline=begin+100.
            snapshot_dir=a.output.parent/"map_snapshots"
            n.snapshot("before_goal",snapshot_dir,target,0.)
            for attempt in range(2):
                goal.pose.header.stamp=n.get_clock().now().to_msg()
                future=n.action.send_goal_async(goal,feedback_callback=n.feedback)
                rclpy.spin_until_future_complete(n,future,timeout_sec=min(15.,max(0.,deadline-time.monotonic())))
                handle=future.result() if future.done() else None
                reason="goal_rejected"
                status=None;error=None;error_msg=None
                attempt_begin=time.monotonic()-begin
                cancel_request=None; cancel_accepted=False; pause_requested=False; cancel_deadline=None
                if handle is not None and handle.accepted:
                    result=handle.get_result_async();reason="action_timeout"
                    while time.monotonic()<deadline and not result.done():
                        rclpy.spin_once(n,timeout_sec=.05);n.record(time.monotonic()-begin)
                        if not result.done() and should_pause(n.healthy,attempt,pause_requested):
                            pause_requested=True
                            n.snapshot("stale_detected",snapshot_dir,target,time.monotonic()-begin)
                            cancel_request=handle.cancel_goal_async()
                            cancel_deadline=min(deadline,time.monotonic()+8.)
                        if cancel_request is not None and cancel_request.done():
                            reply=cancel_request.result()
                            cancel_accepted=bool(reply and reply.goals_canceling)
                        if cancel_deadline is not None and time.monotonic()>=cancel_deadline and not result.done():
                            reason="cancel_result_timeout";break
                    if cancel_request is not None and cancel_request.done():
                        reply=cancel_request.result()
                        cancel_accepted=bool(reply and reply.goals_canceling)
                    if result.done():
                        response=result.result();status=response.status
                        error=getattr(response.result,"error_code",None);error_msg=getattr(response.result,"error_msg",None)
                        reason="action_finished"
                    else:
                        handle.cancel_goal_async()
                attempts.append(dict(attempt=attempt+1,start_s=attempt_begin,end_s=time.monotonic()-begin,
                                     status=status,error=error,error_msg=error_msg,reason=reason,
                                     pause_requested=pause_requested,cancel_accepted=cancel_accepted))
                if not can_resume(status,error,attempt,pause_requested,cancel_accepted):
                    break
                # A confirmed sensor-triggered cancellation or terminal TF abort permits one retry of the SAME goal.
                # Wait for a sustained healthy scan stream and an available map TF.
                # No injection timing or ground truth is used in this decision.
                stable_since=None
                retry_until=min(deadline,time.monotonic()+12.)
                while time.monotonic()<retry_until:
                    rclpy.spin_once(n,timeout_sec=.05)
                    now=time.monotonic();n.record(now-begin)
                    if n.healthy is True and n.last_scan is not None and now-n.last_scan<.35 and n.localization() is not None:
                        if stable_since is None:stable_since=now
                        if now-stable_since>=.8:break
                    else:stable_since=None
                else:
                    reason="retry_readiness_timeout";break
                if not n.stack_active():
                    reason="retry_stack_inactive";break
                n.snapshot("before_retry",snapshot_dir,target,time.monotonic()-begin)
            for _ in range(10):rclpy.spin_once(n,timeout_sec=.05)
            n.snapshot("terminal",snapshot_dir,target,time.monotonic()-begin)
        loc=n.localization()
        distance=math.dist(start,n.truth) if start is not None and n.truth is not None else None
        terminal=math.hypot(loc.translation.x-target[0],loc.translation.y-target[1]) if loc and target else None
        stale=any(r["healthy"] is False for r in n.trace)
        resumed=any(r["healthy"] is True for r in n.trace[next((i for i,r in enumerate(n.trace) if r["healthy"] is False),len(n.trace)):])
        cells=sum(v>=0 for v in n.map.data) if n.map else 0
        passed=(status==GoalStatus.STATUS_SUCCEEDED and distance is not None and 1.2<=distance<=2.1 and terminal is not None and terminal<=.23 and cells>100 and n.feedback_count>0 and (not a.inject or stale and resumed))
        out=dict(passed=passed,reason=reason,status=status,error=error,error_msg=error_msg,truth_displacement_m=distance,map_goal_error_m=terminal,known_map_cells=cells,scan_count=n.scans,feedback_count=n.feedback_count,stale_seen=stale,resumed=resumed,attempts=attempts,target_map_xy=target,slam_variant=a.slam_variant,world_variant=a.world_variant,map_snapshots=n.snapshots,trace=n.trace)
        a.output.write_text(json.dumps(out,indent=2)+"\n")
        if n.map:
            m=n.map; pixels=bytes(205 if v<0 else round(254*(1-v/100)) for y in range(m.info.height-1,-1,-1) for v in m.data[y*m.info.width:(y+1)*m.info.width])
            a.output.with_name("map.pgm").write_bytes(f"P5\n{m.info.width} {m.info.height}\n255\n".encode()+pixels)
            a.output.with_name("map.json").write_text(json.dumps(dict(width=m.info.width,height=m.info.height,resolution=m.info.resolution,origin=[m.info.origin.position.x,m.info.origin.position.y])))
        print(json.dumps({k:v for k,v in out.items() if k!="trace"}))
        if not passed:raise SystemExit(1)
    finally:n.destroy_node();rclpy.shutdown()
if __name__=="__main__":main()
