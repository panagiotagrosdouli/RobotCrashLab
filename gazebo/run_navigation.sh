#!/usr/bin/env bash
set -eo pipefail
cd "$(dirname "$0")/.."
source /opt/ros/jazzy/setup.bash
source gazebo/process.sh
export PYTHONPATH="$PWD:${PYTHONPATH:-}" ROS_DOMAIN_ID=73 GZ_PARTITION="crashlab-nav-$$"
export LIBGL_ALWAYS_SOFTWARE=1 QT_X11_NO_MITSHM=1
export XDG_RUNTIME_DIR="$(mktemp -d)"
chmod 700 "$XDG_RUNTIME_DIR"
out="$PWD/results/navigation"; mkdir -p "$out"
mode="${1:-fault}"
variant="${2:-scan_matching}"
world_variant="${3:-stable}"
[[ "$world_variant" == stable || "$world_variant" == legacy ]]
world=gazebo/worlds/navigation_lab.sdf
if [[ "$world_variant" == stable ]]; then world=gazebo/worlds/navigation_lab_stable.sdf; fi
cp "$world" "$out/world.sdf"
printf '%s\n' "$world_variant" > "$out/world_variant.txt"
[[ "$variant" == scan_matching || "$variant" == odometry_only ]]
cp gazebo/slam.yaml "$out/slam.yaml"
if [[ "$variant" == odometry_only ]]; then
  sed -i 's/use_scan_matching: true/use_scan_matching: false/' "$out/slam.yaml"
  grep -q 'use_scan_matching: false' "$out/slam.yaml"
fi
printf '%s\n' "$variant" > "$out/slam_variant.txt"
[[ "$mode" == clean || "$mode" == fault ]]
pids=(); recorder=""; bag=""; gate=""; finalize_rc=0
stop(){
  for p in "$recorder" "$bag" "$gate"; do
    if [[ -n "$p" ]]; then kill -INT "$p" 2>/dev/null || true; fi
  done
  bounded_stop "$recorder" recorder || finalize_rc=1
  bounded_stop "$bag" bag || finalize_rc=1
  bounded_stop "$gate" gate || finalize_rc=1
  for p in "${pids[@]}"; do kill -TERM "$p" 2>/dev/null || true; done
}
trap stop EXIT
launch(){ local name="$1"; shift; "$@" >"$out/$name.log" 2>&1 & pids+=("$!"); }
# Background processes need normal SIGINT semantics for finalized bags and videos.

launch openbox openbox
launch gazebo gz sim -v 4 -s -r "$world"
launch bridge ros2 run ros_gz_bridge parameter_bridge '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock' '/crashlab/cmd_vel@geometry_msgs/msg/Twist]gz.msgs.Twist' '/odom@nav_msgs/msg/Odometry[gz.msgs.Odometry' '/crashlab/tf@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V' '/model/crashbot/pose@tf2_msgs/msg/TFMessage[gz.msgs.Pose_V' '/crashlab/scan_raw@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan' '/crashlab/imu_raw@sensor_msgs/msg/Imu[gz.msgs.IMU' --ros-args -r /crashlab/tf:=/tf
launch static_tf ros2 run tf2_ros static_transform_publisher --x 0 --y 0 --z .225 --frame-id base_link --child-frame-id laser
# Validate actual simulator data before launching the GUI or navigation stack.
if ! python3 gazebo/preflight.py --output "$out/preflight.json" --timeout 45; then
  timeout 8 gz topic -l >"$out/gz_topics.txt" 2>&1 || true
  tail -60 "$out/gazebo.log" "$out/bridge.log" || true
  exit 1
fi
launch gazebo_gui gz sim -v 4 -g
flags=(); [[ "$mode" == fault ]] && flags+=(--inject)
interruptible python3 gazebo/nav_gate.py "${flags[@]}" --output "$out/gate.json" >"$out/gate.log" 2>&1 & gate=$!
python3 gazebo/nav_config.py "$out/nav2.yaml"
launch slam ros2 launch slam_toolbox online_async_launch.py use_sim_time:=true slam_params_file:="$out/slam.yaml"
launch nav2 ros2 launch nav2_bringup navigation_launch.py use_sim_time:=true autostart:=true use_composition:=False params_file:="$out/nav2.yaml"
launch rviz rviz2 -d gazebo/navigation.rviz --ros-args -p use_sim_time:=true
for i in $(seq 1 60); do
  wmctrl -lp > "$out/windows.txt"
  rviz="$(awk 'tolower($0) ~ /rviz/ {print $1; exit}' "$out/windows.txt")"
  gz="$(awk 'tolower($0) !~ /rviz/ && tolower($0) ~ /gazebo sim|gz sim/ {print $1; exit}' "$out/windows.txt")"
  if [[ -n "$rviz" && -n "$gz" && "$rviz" != "$gz" ]]; then break; fi
  sleep 1
done
if [[ -z "$rviz" || -z "$gz" || "$rviz" == "$gz" ]]; then echo "Missing distinct simulator windows"; cat "$out/windows.txt"; exit 1; fi
for win in "$rviz" "$gz"; do wmctrl -i -r "$win" -b remove,maximized_vert,maximized_horz; done
wmctrl -i -r "$gz" -e 0,0,0,790,850
wmctrl -i -r "$rviz" -e 0,800,0,790,850
interruptible ffmpeg -nostdin -hide_banner -loglevel warning -y -f x11grab -framerate 10 -video_size 1600x900 -i "$DISPLAY" -c:v libx264 -preset ultrafast -crf 24 -threads 2 -pix_fmt yuv420p "$out/capture.mkv" >"$out/ffmpeg.log" 2>&1 & recorder=$!
interruptible ros2 bag record -o "$out/bag" /clock /crashlab/scan_raw /scan /crashlab/imu_raw /odom /map /tf /tf_static /cmd_vel /crashlab/cmd_vel /model/crashbot/pose /crashlab/lidar_healthy /global_costmap/costmap /local_costmap/costmap /global_costmap/costmap_updates /plan >"$out/bag.log" 2>&1 & bag=$!
rc=0
timeout 250 python3 gazebo/nav_mission.py "${flags[@]}" --output "$out/mission.json" --slam-variant "$variant" --world-variant "$world_variant" || rc=$?
sleep 2
stop; trap - EXIT
if [[ "$finalize_rc" != 0 ]]; then rc=1; fi
if [[ -s "$out/capture.mkv" ]]; then
  ffmpeg -v error -y -i "$out/capture.mkv" -c copy -movflags +faststart "$out/mission.mp4" || rc=1
  ffprobe -v error -show_format -show_streams -of json "$out/mission.mp4" >"$out/video_metadata.json" || rc=1
  ffmpeg -v error -y -i "$out/mission.mp4" -t 25 -vf 'fps=5,scale=800:-1' "$out/preview.gif" || rc=1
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
attitude_flags=(); [[ "$world_variant" == stable ]] && attitude_flags+=(--max-tilt-deg 5)
python3 -m robotcrashlab.pose_forensics "$out/bag/bag_0.mcap" --output "$out/attitude_audit.json" "${attitude_flags[@]}" || rc=1
python3 gazebo/verify_evidence.py navigation "$out" --mode "$mode" || rc=1
if [[ "$rc" != 0 ]]; then
  for log in nav2 slam gazebo gazebo_gui bridge rviz gate ffmpeg bag; do echo "=== $log ==="; tail -35 "$out/$log.log" 2>/dev/null || true; done
fi
exit "$rc"
