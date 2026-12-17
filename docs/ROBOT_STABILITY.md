# Mechanical support diagnosis and correction

## Recorded evidence (legacy world)

Source: original [odometry-only fault trial](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50034085670/artifacts/17106088717), bag/bag_0.mcap. Nearest Gazebo model-pose stamp matched to each raw LaserScan source stamp, within 17 ms for the rows below. The recorded ground-truth quaternion is decoded as CDR1; pitch is derived from the normalized quaternion.

| Scan time (s) | Pitch (deg) | Minimum raw range (m) |
|---:|---:|---:|
| 4.1 | 0.00 | 1.691 |
| 4.6 | 2.24 | 1.807 |
| 4.7 | 8.47 | 1.360 |
| 4.8 | 15.84 | 0.758 |
| 4.9 | 25.65 | 0.469 |
| 5.6 | 27.85 | 0.438 |
| 6.1 | 27.85 | 0.438 |

At 5.6 s, model origin z approximately 0.0087 m and pitch 27.85 degrees. For a horizontal floor at z=0, nominal LiDAR offset 0.225 m along body Z, the shortest continuous planar beam to the floor is (z + 0.225 cos(pitch)) / sin(pitch), approximately 0.444 m, within 6 mm of the measured minimum 0.438 m. The data strongly support floor interception from chassis tilt as the explanation for the unexpected close returns, not a pure scan matching failure. This approximate geometric check does not identify every beam or exclude other errors. Actual recorded pose is used for retrospective diagnosis only.

## Candidate mechanical correction

The legacy model has two driven wheels and only one rear support, leaving no forward support when braking. The new `navigation_lab_stable.sdf` adds a 35 mm-radius low-friction spherical front support at x=+0.12 m, z=0.035 m, with 0.05 kg mass and a fixed joint, symmetric to the rear support. It is an idealized sliding caster/contact model, not a detailed caster joint. It remains within the existing 0.23 m radius. All previous links, sensors, obstacle geometry, wheel geometry, collision monitor, watchdog and action thresholds remain unchanged. No floor returns are filtered or deleted. The original SDF is preserved.

The native workflow now defaults to stable support geometry across the same four clean/fault × scan matching arms, with the old model selectable by workflow_dispatch or the third script argument. It retains the exact world and variant in artifacts. A separate post-run audit checks actual 3D attitude from the original bag. Stable jobs require at least ten paired raw scan/pose samples and maximum recorded tilt <=5 degrees in addition to the prior mission and evidence gates. A failed gate is retained, not converted to a pass. This is a commissioning threshold, not a certified stability or safety limit.

Run locally:
```bash
xvfb-run -a -s '-screen 0 1600x900x24' bash gazebo/run_navigation.sh fault scan_matching stable
```
For the original geometry substitute legacy. For retrospective pose forensics:
```bash
python -m robotcrashlab.pose_forensics /path/to/bag/bag_0.mcap --output attitude.json
```

The corrected model has not yet been validated in native Gazebo. A successful rerun would support the mechanical diagnosis but would not establish real-hardware performance, general robustness, or collision freedom.
