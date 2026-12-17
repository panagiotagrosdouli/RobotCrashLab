"""Generate configuration from the installed Jazzy Nav2 defaults."""
from pathlib import Path
import sys
import yaml
from ament_index_python.packages import get_package_share_directory

def main():
    out=Path(sys.argv[1])
    cfg=yaml.safe_load((Path(get_package_share_directory("nav2_bringup"))/"params/nav2_params.yaml").read_text())
    for name in ("controller_server","planner_server","behavior_server","bt_navigator","velocity_smoother","collision_monitor","waypoint_follower"):
        if name in cfg:
            p=cfg[name]["ros__parameters"]
            p["use_sim_time"]=True
            if name in ("controller_server","behavior_server","velocity_smoother","collision_monitor"):
                p["enable_stamped_cmd_vel"]=False
            if "robot_base_frame" in p:p["robot_base_frame"]="base_link"
            if "base_frame_id" in p:p["base_frame_id"]="base_link"
    c=cfg["controller_server"]["ros__parameters"]
    c["odom_topic"]="/odom"
    c["general_goal_checker"].update(xy_goal_tolerance=.18,yaw_goal_tolerance=.35)
    for name in c.get("progress_checker_plugins",["progress_checker"]):
        c[name].update(required_movement_radius=.10,movement_time_allowance=25.)
    follow=c.get("FollowPath",{})
    follow["transform_tolerance"]=.5
    if "MPPIController" in follow.get("plugin",""):
        follow["vx_max"]=.23
        follow["vx_min"]=-.15
    # Defaults may be DWB or MPPI. Set only parameters supported by that plugin.
    if "DWBLocalPlanner" in follow.get("plugin",""):
        follow.update(max_vel_x=.22,max_speed_xy=.22,min_vel_x=0.,min_speed_xy=0.)
    for scope in ("local_costmap","global_costmap"):
        p=cfg[scope][scope]["ros__parameters"]
        p.update(use_sim_time=True,robot_base_frame="base_link",robot_radius=.23,transform_tolerance=.5)
        for layer in ("obstacle_layer","voxel_layer"):
            if layer in p:
                for name in p[layer].get("observation_sources","scan").split():
                    if name in p[layer]:p[layer][name]["topic"]="/scan"
        if "inflation_layer" in p:p["inflation_layer"]["inflation_radius"]=.42
    if "collision_monitor" in cfg:
        p=cfg["collision_monitor"]["ros__parameters"]
        p["base_frame_id"]="base_link"
        p["odom_frame_id"]="odom"
        p["cmd_vel_out_topic"]="cmd_vel"
    out.write_text(yaml.safe_dump(cfg,sort_keys=False))

if __name__=="__main__":main()
