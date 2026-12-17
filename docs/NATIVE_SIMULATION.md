# Native simulation: CrashBot

A custom SDFormat differential-drive model for Gazebo Harmonic contains two wheel joints, a fixed low-friction caster, collision geometry, masses, inertias and a floor. The DiffDrive system accepts ROS 2 Twist commands through ros_gz_bridge; the bridge also exposes wheel odometry and Gazebo model pose via PosePublisher. The experiment is a straight corridor, not an obstacle-avoidance or Nav2 benchmark.

Ubuntu 24.04 / ROS 2 Jazzy:
```bash
sudo apt install ros-jazzy-ros-gz
bash gazebo/run_native.sh abort
bash gazebo/run_native.sh recover
```

For GUI inspection, open the world separately with `gz sim -r gazebo/worlds/crashlab.sdf`. The two headless trials launch fresh worlds. The command gate sends zero velocity for wall-clock seconds 2–4 (an injected command interruption, not a physical motor failure). The abort policy then stays stopped; recovery resumes. Both use odometry feedback; model pose is recorded separately as simulator ground truth. The script requires odometry, model pose, zero fault commands and bounded actual displacement before accepting a trial. The native workflow retains raw traces and process logs even on failure. Wall-clock timing and simulation speed can affect outcomes; no fixed simulation-time guarantee. This is a commissioning experiment, not evidence of Nav2 performance, lidar faults or hardware safety.

The continuous Python model is separate: exact unicycle integration with wheel-speed inputs, circular clearance and a constructed detour. Its outputs do not establish native Gazebo success.

References: [Gazebo Harmonic ROS integration](https://gazebosim.org/docs/harmonic/ros2_integration/), [DiffDrive system](https://gazebosim.org/api/sim/8/classgz_1_1sim_1_1systems_1_1DiffDrive.html).
