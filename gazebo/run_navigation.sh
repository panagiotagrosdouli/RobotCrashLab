#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
source /opt/ros/jazzy/setup.bash
export PYTHONPATH="$PWD:${PYTHONPATH:-}" ROS_DOMAIN_ID=73 GZ_PARTITION="crashlab-nav-$$"
export LIBGL_ALWAYS_SOFTWARE=1 QT_X11_NO_MITSHM=1
export XDG_RUNTIME_DIR="$(mktemp -d)"
chmod 700 "$XDG_RUNTIME_DIR"
out="$PWD/results/navigation"; mkdir -p "$out"
mode="${1:-fault}"
[[ "$mode" == clean || "$mode" == fault ]]
pids=(); recorder=""; bag=""; gate=""
stop(){
  for p in "$recorder" "$bag" "$gate"; do
    if [[ -n "$p" ]]; then kill -INT "$p" 2>/dev/null || true; fi
  done
  for p in "$recorder" "$bag" "$gate"; do
    if [[ -n "$p" ]]; then
      for i in $(seq 1 15); do kill -0 "$p" 2>/dev/null || break; sleep .2; done
      kill -TERM "$p" 2>/dev/null || true; wait "$p" 2>/dev/null || true
    fi
  done
  for p in "${pids[@]}"; do kill -TERM "$p" 2>/dev/null || true; done
}
trap stop EXIT
launch(){ local name="$1"; shift; "$@" >"$out/$name.log" 2>&1 & pids+=("$!"); }
# Background processes need normal SIGINT semantics for finalized bags and videos.
interruptible(){ python3 -c 'import os,signal,sys; signal.signal(signal.SIGINT,signal.SIG_DFL); os.execvp(sys.argv[1],sys.argv[1:])' "$@"; }
launch openbox openbox
launch gazebo gz sim -r gazebo/worlds/navigation_lab.sdf
launch bridge ros2 run ros_gz_bridge parameter_bridge '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock' '/crashlab/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist' '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry' '/crashlab/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V' '/model/crashbot/pose@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V' '/crashlab/scan_raw@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan' '/crashlab/imu_raw@sensor_msgs/msg/Imu[gz.msgs.IMU' --ros-args -r /crashlab/tf:=/tf
launch static_tf ros2 run tf2_ros static_transform_publisher --x 0 --y 0 --z .225 --frame-id base_link --child-frame-id laser
flags=(); [[ "$mode" == fault ]] && flags+=(--inject)
interruptible python3 gazebo/nav_gate.py "${flags[@]}" --output "$out/gate.json" >"$out/gate.log" 2>&1 & gate=$!
python3 gazebo/nav_config.py "$out/nav2.yaml"
launch slam ros2 launch slam_toolbox online_async_launch.py use_sim_time:=true slam_params_file:="$PWD/gazebo/slam.yaml"
launch nav2 ros2 launch nav2_bringup navigation_launch.py use_sim_time:=true autostart:=true use_composition:=False params_file:="$out/nav2.yaml"
launch rviz rviz2 -d gazebo/navigation.rviz --ros-args -p use_sim_time:=true
for i in $(seq 1 60); do
  wmctrl -lp > "$out/windows.txt"
  rviz="$(awk 'tolower($0) ~ /rviz/ {print $1; exit}' "$out/windows.txt")"
  gz="$(awk 'tolower($0) ~ /gazebo|gz sim/ {print $1; exit}' "$out/windows.txt")"
  if [[ -n "$rviz" && -n "$gz" && "$rviz" != "$gz" ]]; then break; fi
  sleep 1
done
[[ -n "$rviz" && -n "$gz" && "$rviz" != "$gz" ]]
for win in "$rviz" "$gz"; do wmctrl -i -r "$win" -b remove,maximized_vert,maximized_horz; done
wmctrl -i -r "$gz" -e 0,0,0,790,850
wmctrl -i -r "$rviz" -e 0,800,0,790,850
interruptible ffmpeg -nostdin -hide_banner -loglevel warning -y -f x11grab -framerate 10 -video_size 1600x900 -i "$DISPLAY" -c:v libx264 -preset ultrafast -crf 24 -threads 2 -pix_fmt yuv420p -movflags +faststart "$out/mission.mp4" >"$out/ffmpeg.log" 2>&1 & recorder=$!
interruptible ros2 bag record -o "$out/bag" /clock /crashlab/scan_raw /scan /crashlab/imu_raw /odom /map /tf /tf_static /cmd_vel /crashlab/cmd_vel /model/crashbot/pose /crashlab/lidar_healthy >"$out/bag.log" 2>&1 & bag=$!
rc=0
timeout 250 python3 gazebo/nav_mission.py "${flags[@]}" --output "$out/mission.json" || rc=$?
sleep 2
stop; trap - EXIT
if [[ -s "$out/mission.mp4" ]]; then
  ffprobe -v error -show_format -show_streams -of json "$out/mission.mp4" >"$out/video_metadata.json"
  ffmpeg -v error -y -i "$out/mission.mp4" -t 25 -vf 'fps=5,scale=800:-1' "$out/preview.gif"
else rc=1; fi
if [[ -f "$out/bag/metadata.yaml" ]]; then ros2 bag info "$out/bag" >"$out/bag_info.txt"; else rc=1; fi
python3 - "$out" "$mode" <<'PY' || rc=1
import json,sys
from pathlib import Path
out=Path(sys.argv[1]);g=json.loads((out/"gate.json").read_text())
assert g["raw"]>20 and g["forwarded"]>20
if sys.argv[2]=="fault":
    assert g["dropped"]>5
    stale=[r for r in g["rows"] if not r["healthy"]]
    assert len(stale)>5 and all(r["output_v"]==r["output_w"]==0 for r in stale)
    assert any(r["healthy"] and r["dropped"]>5 and abs(r["output_v"])>.02 for r in g["rows"])
else: assert g["dropped"]==0
print("Gate receipt:",{k:v for k,v in g.items() if k!="rows"})
PY
if [[ -f "$out/mission.json" ]]; then python3 -m robotcrashlab.report "$out/mission.json" || rc=1; fi
exit "$rc"
