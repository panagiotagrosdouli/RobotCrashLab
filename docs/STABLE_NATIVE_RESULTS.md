# Stabilized native navigation — verified results

Original run: [50047608318](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50047608318), evaluated commit `9ff0b2e32a75e109be1a9656f420645eac52ab66`. The four original artifacts were inspected; the failed startup arm remains in the denominator. The newly added symmetric front support is a candidate mechanical change, not a safety certification.

| Arm | Mission / evidence | Truth displacement (m) | Terminal map goal error (m) | Max tilt (deg) | LiDAR drops |
|---|---|---:|---:|---:|---:|
| [Clean, scan matching](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50047608318/artifacts/17114475209) | pass / pass | 1.431769 | 0.161114 | 0.00000283 | 0 |
| [Clean, odometry only](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50047608318/artifacts/17114255465) | pass / pass | 1.439422 | 0.160420 | 0.00000226 | 0 |
| [Fault, odometry only](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50047608318/artifacts/17113460735) | pass / pass | 1.438066 | 0.166442 | 0.004491 | 20 |
| [Fault, scan matching](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50047608318/artifacts/17112408579) | fail / fail (readiness timeout) | unavailable | unavailable | unavailable | 0 (not reached) |

The fault/odometry-only arm observed stale LiDAR, recovered forwarding and finished with Nav2 status 4/error 0; 142 matched scan/pose samples and the 5-degree attitude gate passed. No assertion that the fault/scan-matching arm recovered. Only one trial per cell, not a statistical result. Terminal goal error is in the map frame, not world-frame endpoint accuracy. The native fault-recovery MP4 is 18.1 s, with original source SHA-256 `bbf51b60f5126d8e99e68390364136aa0b6b943308296273613033a5a86d46c4`. Its publication workflow verifies every original evidence receipt hash and decodes the video. Original bags remain available in artifacts.

Prior failed and clean recordings remain unchanged. The new capture publishes to docs/demo-stable-recovery only after checks pass.
