# RobotCrashLab — Robotics Failure & Recovery Benchmark

## Successful stabilized LiDAR recovery — native Gazebo

[![Successful LiDAR recovery with active SLAM — actual animated simulation](docs/demo-scan-recovery/demo.gif)](docs/demo-scan-recovery/mission.mp4)

**[Watch the scan-matching recovery MP4](docs/demo-scan-recovery/mission.mp4)** · [Earlier odometry-only recovery](docs/demo-stable-recovery/mission.mp4)

[Watch native fault-recovery MP4](docs/demo-stable-recovery/mission.mp4) · [Four-arm results](docs/STABLE_NATIVE_RESULTS.md) · [Original CI](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50047608318). The first stabilized run passed three of four arms; one scan-matching startup failed and subsequently passed on explicit retry. The new startup-validated run passed **all four arms**, including actual LiDAR recovery with scan matching enabled. [Replication results](docs/NATIVE_REPLICATION.md). Not general hardware validation.


[![RobotCrashLab — live Gazebo and RViz2 autonomous navigation](docs/demo-clean/demo.gif)](docs/demo-clean/mission.mp4)

**Real simulation:** ROS 2 Jazzy · Gazebo Harmonic · live SLAM Toolbox · Nav2 · RViz2

[Full video and raw evidence (original CI artifact)](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50029261257/artifacts/17103587565) · [Experiment results](docs/CLEAN_NAVIGATION_PASS.md) · [Native CI](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/workflows/native-navigation.yml)

The recording is from a **successful clean navigation mission**, not a LiDAR fault-recovery demonstration. The full job passed motion, map, bag and video evidence checks. Gazebo ground-truth displacement: 1.438 m; terminal map-frame error: 0.162 m; 8,520 known map cells. The animated preview is generated from the original screen recording, not an illustration.

A reproducible ROS 2 / Gazebo robotics reliability benchmark, with lightweight CPU baselines and native sensor and navigation trials.

**Status: native simulation research prototype.** The executable experiments use synthetic data, not physical robot measurements. No scientific novelty, hardware performance, or general safety guarantee is asserted.

## Native simulation demo

A genuine Gazebo Harmonic / RViz2 screen recording from the LiDAR-fault commissioning trial (8.9 s, 1600 × 900). The robot moved and SLAM mapped the environment, but the Nav2 action aborted with TF error 102. This is **not** a successful fault-recovery demonstration.

[Download the original video and telemetry artifact](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50028954297/artifacts/17104905322) · [Verified experimental results](docs/VERIFIED_NATIVE_RESULTS.md).

[![Actual Gazebo and RViz2 recording (failed LiDAR commissioning trial)](docs/demo/frame.png)](docs/demo/mission.mp4)

**[Watch / download the original MP4](docs/demo/mission.mp4)** · [Telemetry dashboard](docs/demo/report.html) · [Mission JSON](docs/demo/mission.json) · [Evidence receipt](docs/demo/evidence_receipt.json) · [Checksums](docs/demo/SHA256SUMS)

## Research question

Does online replanning improve task completion when a previously traversable cell becomes blocked?

## Implemented approach

A deterministic 4-neighbor grid simulator injects a route blockage at a specified step. The robot discovers blocked cells only when attempting a move. A stop-on-fault baseline is compared with BFS replanning, using identical maps and fault timing.

## Run in under a minute

Requires Python 3.10+; no GPU or external datasets. From the repository root:

```bash
python -m robotcrashlab
python -m unittest discover -s tests -v
```

Optional installation: `python -m pip install .`. The command prints a reproducible JSON example. See [experimental protocol](docs/EXPERIMENTS.md) for evaluation scope.

## Evaluation

Report completion, executed steps, fault detections, and replans for paired fault and clean runs. The constructed scenario is intentionally small; blocked moves are abstract failures, not physical collision tests.

Actual local demo output and unit-test logs: [PILOT_RESULTS.json](docs/PILOT_RESULTS.json).

## Next milestones

1. Extend the successful four-arm commissioning runs to multiple independent randomized scenarios and seeds.
2. Characterize startup reliability and add contact-based collision evidence.
3. Extend the native fault suite to actuator slip and delayed sensor delivery; compare controllers under paired conditions.

## Contributing

Report reproducible issues with Python version, exact command and observed output. Do not equate synthetic results with real-world validation.

## License

MIT.

## Scheduled multi-fault benchmark

Run `python -m robotcrashlab.sweep --seed 42 --trials 100 --output results/sweep.json` to compare abort and recovery policies across five paired synthetic regimes (clean, blockage, dropout, stall, combined). See [scope and protocol](docs/FAULT_BENCHMARK.md). This is not a ROS 2 or physical robot experiment.

## Continuous mobile robot simulation

```bash
python -m robotcrashlab.continuous --output results/continuous
```

Ten paired continuous-state trials: clean, dropout, stall, obstacle, combined. The differential-drive model integrates wheel velocities, checks obstacle clearance between samples and exports CSV traces, JSON metrics and a trajectory SVG. It is a kinematic model, not rigid-body physics. See [CPU CI](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/workflows/ci.yml) for executed artifacts.

## Native ROS 2 Jazzy / Gazebo Harmonic

A custom two-wheel CrashBot SDF, native Gazebo physics, ROS 2 bridge, model-pose telemetry and automated abort/recover trials are included. Run instructions and precise evidence gates: [native simulation](docs/NATIVE_SIMULATION.md). [Native CI runs](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/workflows/native-gazebo.yml). Native runtime status must be determined from those runs; implementation alone is not a successful simulation.

## Native IMU dropout experiment

A separate Gazebo sensor world, ROS 2 IMU relay, receipt-time watchdog and paired abort/recovery missions are now implemented. The controller does not know the fault schedule. [Experiment protocol](docs/IMU_DROPOUT.md) · [Native sensor workflow](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/workflows/native-sensors.yml). Both native policies subsequently passed mission and independent bag evidence gates (100 actual dropped messages per run). See [verified native results](docs/VERIFIED_NATIVE_RESULTS.md).

The initial native command interruption recovery run passed with 1.248758 m Gazebo model displacement and 1.242874 m wheel odometry displacement. [Original run and trace](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50025847435/artifacts/17101817487). This is separate from sensor-dropout validation.

## Live Gazebo + SLAM + Nav2 + RViz2

Native LiDAR/IMU navigation world, live SLAM Toolbox, Nav2 action client, LiDAR fault relay and command gate, independent ground-truth evaluation, ROS bags and actual GUI recording are implemented. [Commissioning protocol](docs/NAVIGATION.md) · [Native navigation CI](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/workflows/native-navigation.yml). Success is conditional on the actual workflow outcomes; no video or mission success is claimed before artifacts exist. [Research manuscript plan](paper/RESEARCH_PLAN.md).

## Mission telemetry dashboard

Generate a standalone report from a recorded native mission: `python -m robotcrashlab.report results/navigation/mission.json`. The report includes observed metrics, raw trajectory samples and the genuine recording if present. Failed missions remain marked as failed. The navigation workflow publishes the report with its raw evidence.

## Evidence integrity

Native sensor and navigation trials now write an independent acceptance receipt, check finalized ROS bag topic counts, and hash the available mission/video/map evidence. [Acceptance protocol](docs/EVIDENCE_ACCEPTANCE.md). Failed or incomplete recordings cannot satisfy the evidence gate.

### Navigation commissioning evidence

The first fault-mode Nav2 mission aborted (error 102, 0.598 m Gazebo displacement); its recording did not finalize. No successful full navigation is claimed. See [observed failure and corrective experiment](docs/NAVIGATION_COMMISSIONING_2026-12-17.md).

### Verified native evidence update

The clean Nav2 action succeeded (1.425 m actual displacement, 0.079 m terminal map error); its video finalization failed. The fault-mode action aborted, but its 8.9 s native Gazebo/RViz video was successfully decoded. Both full navigation jobs failed. [Results and artifacts](docs/VERIFIED_NATIVE_RESULTS.md). A bounded same-goal retry for transient TF abort is implemented separately and pending native validation.

## Source timestamp integrity benchmark

Compare receipt-only, permissive source-aware and strict invalid-arrival policies on reproducible synthetic timestamp faults. See [protocol and original results](docs/SOURCE_WATCHDOG.md) and [original executed benchmark](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50029901849). The strict policy is a synthetic experiment, not yet deployed in native control. Native physics and IMU CI now use path filters to avoid unnecessary full simulator installs after unrelated changes.

## Mixed-validity sensor traffic

[Phase 3 protocol](docs/PHASE3.md) · [CI results and artifacts](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/workflows/phase3.yml).

## Independent published-media audit

[Offline audit and scope](docs/DEMO_AUDIT.md) · [CI](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/workflows/evidence-audit.yml).

## SLAM map connectivity diagnosis

The new offline map audit compares the original successful and failed navigation maps without changing occupied cells or weakening collision margins. [Diagnosis and reproducibility protocol](docs/MAP_CONNECTIVITY_DIAGNOSIS.md).

## Native SLAM ablation

A four-arm clean/fault × scan-matching/odometry-only experiment now captures SLAM maps and global costmaps at mission transitions. The previous pause/resume trial successfully canceled and reissued the goal but still aborted at the planner. [Protocol and observed failure](docs/SLAM_ABLATION.md). No collision margins or mission acceptance thresholds are relaxed.

## Raw LiDAR forensics

Actual ROS bag decoding found a substantial change in raw LaserScan ranges during the failed odometry-only trial, before the relay resumed forwarding. [Measured evidence and reproducible audit](docs/SCAN_FORENSICS.md). Neither obstacle deletion nor a scan-matching-only fix is justified by these data.

## Mechanical stability diagnosis

Original 3D Gazebo model-pose telemetry revealed approximately 28° forward pitch during the LiDAR outage. The observed close returns are consistent with floor interception by the tilted scan plane. A separate stabilized world adds a front support without reducing collision margins, and native CI now checks recorded tilt as well as navigation success. [Recorded evidence and correction](docs/ROBOT_STABILITY.md). The corrected native model remains under validation.

## Independent trajectory clearance

A read-only geometric audit uses recorded Gazebo ground truth and the exact SDF static obstacles to measure sampled clearance of a conservative circular footprint. [Protocol](docs/CLEARANCE_AUDIT.md). This is separate from physical contact validation; no collision-free claim is made from sparse samples.
