# Reproducible sensor-fault and recovery evaluation for ROS 2 mobile robots

**Working manuscript — not submitted; novelty and generalization pending.**

## Abstract
We investigate reproducible fault injection and recovery through complementary grid, continuous kinematic, and native ROS 2/Gazebo experiments. A receipt-time watchdog, timestamp-aware monitor and windowed quality gate are compared on paired synthetic schedules. In the reordered-message regime, the windowed gate reduced fault-regime enabled ticks from 40 to 3 while introducing additional recovery delay. A separate native IMU experiment completed recovery to a 1.5 m odometry target after 100 dropped messages. A clean native Nav2 mission passed; the published LiDAR fault trial failed and remains part of the evidence. These results establish limited integration feasibility, not general safety or superiority.

## Methods
Predefine fault regime, duration, independent seeds and acceptance criteria. Report all attempts, including readiness and evidence failures. Distinguish source age from elapsed detection latency. The synthetic windowed gate uses periodic expected slots and synchronized clocks; it is not deployed in the native controller. Native results use model pose, odometry and independent evidence receipts.

## Results
The [window benchmark](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50031127825) passed 42 unit tests. The receipt and source-only policies remained enabled for all 40 reordered-regime ticks; the window policy remained enabled for 3 and detected the regime in 0.3 s (30/30 seeds). Clean commissioning disabled 5 ticks instead of 2. In dropout, mean recovery latency increased from 0.2 s to 0.4 s relative to source-only monitoring.

The [native IMU evidence](../docs/VERIFIED_NATIVE_RESULTS.md) records 100 dropped messages in each of two missions, with truth displacement 0.734136 m (abort) and 1.514917 m (recover). The [clean Nav2 mission](../docs/CLEAN_NAVIGATION_PASS.md) records 1.437680284 m truth displacement and 0.162218767 m terminal map-frame goal error. The [failed fault trial](../docs/demo/README.md) records status 6, error 102. An offline [audit](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50032291354) confirmed published manifest integrity and the failed outcome; 1,304 truth samples reproduce the reported displacement of 0.6237753419986233 m. The original bag metadata is not published in the demo folder.

## Limitations
Paired native trials are too few for general efficacy inference. Clock synchronization, physical contacts, independent bag replay, repeated unseen worlds, Nav2 baselines, and hardware validation remain open. No safety guarantee or scientific novelty is asserted.

## External evaluation
See [external validation protocol](../docs/EXTERNAL_VALIDATION.md). Publish failure traces and confidence intervals over independent missions, not correlated telemetry frames.
