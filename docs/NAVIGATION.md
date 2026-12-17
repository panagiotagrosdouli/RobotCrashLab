# Native navigation experiment (commissioning)

The dedicated navigation world includes an actual GPU LiDAR, IMU, collision geometry, walls and crates. Gazebo feeds ROS 2 through ros_gz_bridge. Wheel odometry and the odom-to-base TF feed SLAM Toolbox; a static base-to-laser TF connects the scan. Live mapping provides map-to-odom and occupancy grid to Nav2. A real NavigateToPose action is sent to Nav2, and an independent Gazebo model-pose stream evaluates displacement. The gate consumes Nav2's final Twist stream, suppresses movement when relayed scan receipts are stale and resumes only after fresh scans. A separate injection rule drops real scan messages for two seconds after motion starts; the watchdog does not use this schedule. No physical actuator damage is simulated.

Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic:
```bash
sudo apt install ros-jazzy-ros-gz ros-jazzy-navigation2 ros-jazzy-nav2-bringup ros-jazzy-slam-toolbox ros-jazzy-rviz2 ros-jazzy-rosbag2 xvfb xauth openbox wmctrl ffmpeg libgl1-mesa-dri mesa-vulkan-drivers
xvfb-run -a -s '-screen 0 1600x900x24' bash gazebo/run_navigation.sh fault
```

The acceptance gate requires a successful action, measured motion, terminal map error, populated live map, action feedback and (fault case) a stale-to-healthy transition, actual dropped scans, zero commands while stale and resumed motion. The initial paired missions are commissioning, not a population-level efficacy study or safety guarantee. Video is a genuine X11 recording only if the GUI and ffmpeg run successfully; no mock rendering substitutes for it. Even failed mission logs and recordings are retained. The world uses fixed obstacle geometry, not moving agents. A complete collision contact and swept-body safety benchmark remains future work.
