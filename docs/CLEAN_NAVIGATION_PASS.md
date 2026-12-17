# Verified clean Nav2 mission — 2026-12-17

Source commit: 07f575201d556a7e603bf3f2d3722cb420ca215d. [Full successful job evidence](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50029261257/artifacts/17103587565).

| Metric | Recorded value |
|---|---:|
| Nav2 status / error | 4 / 0 |
| Ground-truth displacement | 1.437680284 m |
| Terminal map-frame goal error | 0.162218767 m |
| Known map cells | 8520 |
| Mission scan count | 82 |
| Action feedback count | 684 |
| Fault relay raw / forwarded / dropped | 121 / 121 / 0 |
| Video | H.264, 1600 × 900, 14.1 s |
| Full independent evidence gate | PASS |

Original MP4 SHA-256: `43c7fb0bf0a301d342aa23d37deb46cb6527da1d7eef710716756aea1ad31141`. The original MP4 was independently decoded and a frame inspected. The paired fault experiment is separate; this clean result establishes integration feasibility, not fault-recovery efficacy.

Bag topic counts: scan 118, Gazebo model pose 347, lidar health 246, raw scan 118, odometry 347, static TF 1, Nav2 velocity 156, raw IMU 590, map 13, gated velocity 247, clock 5907, TF 969.
