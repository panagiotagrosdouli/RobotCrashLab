# Independent sampled ground-truth clearance

The previously published native acceptance verifies mission completion, velocity gating, tilt and original recording integrity. It does not measure physical contact. This separate read-only audit measures a conservative 0.23 m circular footprint against all six static obstacle boxes in the original SDF. It uses recorded Gazebo model poses, not wheel odometry or SLAM, and handles planar rotated boxes. The floor is excluded because wheel-floor contact is intentional. The exact original world is read from the same artifact as the bag.

The workflow evaluates original stable clean/fault odometry-only artifacts from run 50047608318. Report minimum signed clearance, nearest obstacle, number of overlapping samples, pose count and maximum timestamp gap. A nonpositive sampled clearance fails the audit. No simulated measurements are invented; failed trials remain available. This is sampled 2D geometry; it cannot detect every intersample collision, physical contact impulse, dynamic obstacle, or nonplanar body geometry. Contact instrumentation with a positive-control test remains a separate future experiment.

The two original arms passed native mission/evidence checks. A later clean odometry-only run with the new startup sequence also passed: 0.5 s advancing clock, 251 clock samples, 14 odometry samples, 6 valid scans, 14 model pose and 14 TF observations in preflight; 1.430411 m truth displacement, 0.169437 m map error. [New startup run](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50120956498).

## Executed independent results

[Audit run 50121676114](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50121676114): both jobs and all five audit tests passed.

| Original stable arm | Model-pose samples | Max sample gap (s) | Minimum sampled clearance (m) | Overlap samples |
|---|---:|---:|---:|---:|
| Clean, odometry-only | 299 | 0.034 | 0.759256 | 0 |
| Fault, odometry-only | 421 | 0.034 | 0.752702 | 0 |

Nearest static obstacle at minimum in both: crate_1/link/c. This confirms positive sampled 2D clearance in these two trajectories, not absence of physical contact at all times.
