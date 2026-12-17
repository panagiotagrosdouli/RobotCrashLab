# Native LiDAR bag forensics — 2026-12-17

Source: [odometry-only fault trial, original ROS bag](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50034085670/artifacts/17106088717). This is a failed mission, not a recovery demonstration.

Offline decoding of the actual uncompressed MCAP/CDR LaserScan records showed 267 raw packets and 248 relayed packets. Source scan timestamps remained regular in the raw stream. The forwarded stream contained one 2.0 s timestamp gap (4.1 to 6.1 s in simulation time), consistent with 19 missing intermediate packets.

| Source timestamp (s) | Stream | Minimum finite range (m) | Valid returns below 0.5 m | Infinite returns |
|---:|---|---:|---:|---:|
| 4.1 | raw / relayed | 1.6906 | 0 | 19 |
| 4.6 | raw | 1.8073 | 0 | 18 |
| 4.7 | raw | 1.3602 | 0 | 17 |
| 4.8 | raw | 0.7585 | 0 | 17 |
| 4.9 | raw | 0.4691 | 40 | 117 |
| 5.6 | raw | 0.4380 | 58 | 118 |
| 6.1 | raw / relayed | 0.4380 | 58 | 118 |

The dramatic range change is present upstream of the ROS dropout relay and persists on the first resumed scan. Mission ground truth was approximately (0.371, 0.005) m while stopped during the gap. These observations weaken a scan-matching-only explanation but do not identify the origin of the returns. They could represent actual geometry, simulator sensor behavior, or another upstream disturbance. No close return is discarded and no occupancy is modified.

At the stale transition the SLAM graph had 5750 reachable cells at the nominal 0.23 m radius and the target was connected; before retry it had 2194 reachable cells and the target was disconnected. The second action aborted with error 208. Disabling scan matching did not repair the failure.

Run the new read-only audit:
```bash
python -m robotcrashlab.scan_forensics /path/to/bag/bag_0.mcap --output report.json
```
The parser deliberately rejects compressed MCAP, unsupported encoding and missing streams. The CI repeats the measurement on the original artifact. It is not a general rosbag reader.

Next: capture independently timestamped scene/robot pose and scan geometry under a clean/fault comparison; verify whether the new returns correspond to a real obstacle. A connected-map retry guard can prevent futile reissues, but a safe hold is not a successful mission.
