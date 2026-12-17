# Native results — 2026-12-17

Evidence is from commit c4104ff, not from the later retry implementation.

## IMU (both full jobs passed)

| Policy | Ground truth displacement (m) | Dropped / received at relay | First stale sample age (ms) | Stale command samples |
|---|---:|---:|---:|---:|
| Abort | 0.734136 | 100 / 289 | 364.2 | 44 |
| Recover | 1.514917 | 100 / 463 | 358.5 | 44 |

Both saw stale and restored IMU health; recovery reached the 1.5 m odometry target. The measured stale sample age is time since last received IMU message, not latency from the first dropped packet. Both independent bag evidence checks passed. These are one paired constructed experiment, not statistical evidence of general effectiveness.

Artifacts: [abort](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50028954295/artifacts/17104535464), [recover](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50028954295/artifacts/17104430738).

## LiDAR / SLAM / Nav2

| Mode | Nav2 status | Truth displacement (m) | Terminal map error (m) | Known map cells | End-to-end job |
|---|---:|---:|---:|---:|---|
| Clean | 4 (succeeded) | 1.424944 | 0.078855 | 8438 | FAIL (video finalization) |
| Fault | 6 (aborted), error 102 | 0.623775 | 1.046206 | 7299 | FAIL |

Fault run recorded a stale event but not resumption before mission termination. Its actual H.264 screen recording (1600×900, 8.9 s) was decoded and inspected; it shows Gazebo and RViz with live mapping. It is a failed-trial recording, not an example of successful fault recovery. The clean action reached its goal but the MP4 did not finalize. No full navigation evidence gate passed.

Artifacts: [clean](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50028954297/artifacts/17103292182), [fault, with valid video](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50028954297/artifacts/17104905322).

## Next candidate: bounded TF recovery

The controller's transient TF error could terminate an otherwise recoverable mission. The new action client allows one retry only for a terminal TF abort (status 6, error 102), with a sustained healthy scan stream and available localization before retrying the original goal. It retains all attempt outcomes and does not retry timeouts or unrelated failures. Existing mission acceptance thresholds are unchanged. This implementation requires separate native verification; results above are from the prior implementation. Compare no-retry versus retry before claiming superiority.
