# Native IMU fault injection

The sensor world adds the Gazebo IMU system and a 50 Hz IMU attached to CrashBot. Raw Gazebo IMU packets cross ros_gz_bridge onto /crashlab/imu_raw. A separate ROS 2 relay drops actual packets for two wall-clock seconds and forwards the remainder to /crashlab/imu. The mission only subscribes to the latter. It has no access to the schedule or raw IMU stream. Its watchdog uses monotonic receipt time (0.35 s timeout, three consecutive messages to recover). The IMU is a freshness gate, not a fused localization input; the mission uses wheel odometry to reach a straight-line goal.

```bash
sudo apt install ros-jazzy-ros-gz ros-jazzy-rosbag2
bash gazebo/run_sensor.sh abort
bash gazebo/run_sensor.sh recover
```

The acceptance gate checks actual raw packet drops, observed stale and healthy transitions, zero commands during stale periods, independent simulator displacement, and ROS bag metadata. The baseline intentionally latches abort; the recovery policy resumes after observed healthy packets. Raw message timestamps and mission telemetry are retained. The workflow must pass before any native IMU result is asserted. Wall time rather than simulation time governs the interruption; the ground-truth stream is only for evaluation. This is not a hardware safety guarantee or Nav2 benchmark.
