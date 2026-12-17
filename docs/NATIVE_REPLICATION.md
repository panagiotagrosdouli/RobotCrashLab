# Stable native navigation replication — 2026-12-17

## Complete four-arm run with startup validation

Source revision `f3250c123b67c0911c6fbabf76137dc2be04da0e`, [run 50120956498](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50120956498). Every arm passed mission, attitude, video and independent evidence acceptance. All four preflight checks observed 0.5 s of advancing simulation clock and 251 clock / 14 odometry / 6 raw scan / 14 model pose / 14 TF observations.

| Arm | Artifact | Truth displacement (m) | Map goal error (m) | Max tilt (deg) | Drops | Mission wall time (s) |
|---|---|---:|---:|---:|---:|---:|
| Clean, scan matching | [17145794923](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50120956498/artifacts/17145794923) | 1.438237 | 0.161876 | 0.00000283 | 0 | 6.917 |
| Fault, scan matching | [17146423948](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50120956498/artifacts/17146423948) | 1.431624 | 0.162911 | 0.004368 | 19 | 10.108 |
| Clean, odometry-only | [17146454267](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50120956498/artifacts/17146454267) | 1.430411 | 0.169437 | 0.00000241 | 0 | 6.894 |
| Fault, odometry-only | [17146363445](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50120956498/artifacts/17146363445) | 1.439090 | 0.165416 | 0.004604 | 19 | 10.002 |

Both fault arms first canceled the active action (status 5), then reissued the original goal following sensor recovery and succeeded (status 4, error 0). For scan matching the cancellation ended at 1.994 s, reissue started at 4.679 s and success was observed at 10.108 s; for odometry-only those times were 2.050, 4.661 and 10.002 s. Times are wall-clock observations from the mission, not exact sensor failure onset or simulated-time recovery latency.

## Original failed startup and explicit retry

The original stabilized run 50047608318 had three complete passes and one readiness failure, with no simulation telemetry. That failure is preserved in [original results](STABLE_NATIVE_RESULTS.md). The explicit job retry, job [154541885495](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50047608318/job/154541885495), subsequently passed the scan-matching fault arm: 1.430159 m displacement, 0.164414 m map goal error, 0.004211 degrees maximum tilt and 19 dropped scans. The initial result was not retrospectively relabeled.

## Scope

These are repeated commissioning executions of the same small static world and fixed fault schedule, not independent randomized seeds or a population reliability estimate. One observed startup failure remains in the historical record. The two successful scan-matching fault runs and two successful odometry-only fault runs support feasibility, not general superiority or real-hardware safety. Sampled clearance audit is separate from direct contact evidence.

The new recording with scan matching enabled is archived separately from the prior odometry-only video. Original MP4 SHA-256: `f871e956d2450f3794fa90a377d4afdb8994c3d41681247a61119bf52b9c396b`.

The original scan-matching MP4 was independently decoded locally: 1600 × 900, duration 14.7 seconds, SHA-256 matches the evidence receipt. Initial publication attempt 50122009815 verified the receipt but failed because FFmpeg was absent on its runner; a dependency-install step has been added. This publication failure does not invalidate the original native mission.
