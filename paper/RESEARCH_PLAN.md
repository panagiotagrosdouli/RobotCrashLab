# RobotCrashLab — research manuscript plan

Working title: **Reproducible fault-injection and recovery evaluation for ROS 2 mobile robot navigation**

## Research questions
1. Does a sensor receipt-time watchdog suppress commands under controlled message dropout and permit bounded mission recovery?
2. How do completion, downtime, trajectory error and minimum clearance vary by fault type, severity and timing?
3. How do watchdog recovery, stock Nav2 recovery and alternative strategies compare under paired independent scenarios?

## Protocol
Predefine independent worlds, initial poses, fault schedules and policy parameters. Report all attempts (including readiness failures), success, detection latency, recovery latency, task time, independent ground-truth displacement/error and contacts if a verified contact monitor is available. Report paired differences and uncertainty over independent scenarios, not over video frames or repeated identical seeds.

## Evidence available
The initial native command-interruption experiment passed in two policies (recover displacement 1.248758 m, abort 0.457828 m). This is one constructed pair, not evidence of sensor diagnosis. See native run 50025847435. Continuous-model tests are separate. Native IMU and SLAM/Nav2 experiments require their own acceptance gates.

## Remaining work
Complete related-work review and novelty assessment; commission native sensor and navigation runs; evaluate multiple maps/seeds and stronger baselines; preserve bag and video provenance; report negative outcomes. No submitted or accepted publication is claimed.
