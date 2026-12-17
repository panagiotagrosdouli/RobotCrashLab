#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="$PWD:${PYTHONPATH:-}"
policy="${1:-recover}"
[[ "$policy" == abort || "$policy" == recover ]]
mkdir -p results/sensor
export GZ_PARTITION="crashlab-sensor-$policy-$$"
export ROS_DOMAIN_ID=72
gz sim -s -r gazebo/worlds/sensor_lab.sdf >results/sensor/gazebo.log 2>&1 &
sim=$!
bridge="";relay="";bag=""
cleanup(){
  for p in "$bag" "$relay"; do if [[ -n "$p" ]]; then kill -INT "$p" 2>/dev/null || true; wait "$p" 2>/dev/null || true; fi; done
  if [[ -n "$bridge" ]]; then kill "$bridge" 2>/dev/null || true; fi
  kill "$sim" 2>/dev/null || true
}
trap cleanup EXIT
ros2 run ros_gz_bridge parameter_bridge '/crashlab/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist' '/crashlab/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry' '/model/crashbot/pose@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V' '/crashlab/imu_raw@sensor_msgs/msg/Imu[gz.msgs.IMU' >results/sensor/bridge.log 2>&1 &
bridge=$!
# Restore SIGINT for background processes so rosbag metadata and relay logs finalize.
interruptible(){ python3 -c 'import os,signal,sys; signal.signal(signal.SIGINT,signal.SIG_DFL); os.execvp(sys.argv[1],sys.argv[1:])' "$@"; }
# Record independent native streams before starting the fault relay.
interruptible ros2 bag record -o results/sensor/bag /crashlab/imu_raw /crashlab/imu /crashlab/cmd_vel /crashlab/odom /model/crashbot/pose >results/sensor/bag.log 2>&1 &
bag=$!
interruptible python3 gazebo/imu_relay.py --output results/sensor/relay.json >results/sensor/relay.log 2>&1 &
relay=$!
timeout 85 python3 gazebo/sensor_mission.py --policy "$policy" --output results/sensor/mission.json
kill -INT "$relay" 2>/dev/null || true
wait "$relay"; relay=""
kill -INT "$bag" 2>/dev/null || true
wait "$bag" || true; bag=""
python3 - <<'PY'
import json
from pathlib import Path
r=json.loads(Path("results/sensor/relay.json").read_text())
assert r["dropped"]>10 and r["received"]-r["dropped"]>20, r.keys()
assert Path("results/sensor/bag/metadata.yaml").is_file()
print("Verified relay drop counts:",r["dropped"],"of",r["received"])
PY
