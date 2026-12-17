#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
source /opt/ros/jazzy/setup.bash
policy="${1:-recover}"
[[ "$policy" == abort || "$policy" == recover ]]
mkdir -p results/native
export GZ_PARTITION="crashlab-${policy}-$$"
export ROS_DOMAIN_ID=71
gz sim -s -r gazebo/worlds/crashlab.sdf >"results/native/${policy}_gazebo.log" 2>&1 &
sim=$!
bridge=""
cleanup(){ if [[ -n "$bridge" ]]; then kill "$bridge" 2>/dev/null || true; fi; kill "$sim" 2>/dev/null || true; wait "$sim" 2>/dev/null || true; }
trap cleanup EXIT
ros2 run ros_gz_bridge parameter_bridge '/crashlab/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist' '/crashlab/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry' '/model/crashbot/pose@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V' >"results/native/${policy}_bridge.log" 2>&1 &
bridge=$!
timeout 85 python3 gazebo/mission.py --policy "$policy" --output "results/native/${policy}.json"
