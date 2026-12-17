# Native SLAM scan-matching ablation

## Motivation
In run 50033342802 fault mode, the first NavigateToPose goal was canceled successfully at 1.995 s after observed LiDAR staleness. The same goal was sent again at 4.577 s, after observed scan recovery. The second action aborted with error 208; truth displacement 0.5595 m and terminal map error 1.1915 m. The relay dropped 19 of 267 raw scans. The new pause/resume mechanism worked at the action-protocol level, but mission recovery did not.

The independent map audit run 50033343162 passed. At a 0.23 m radius, the earlier clean map had 6476 reachable cells and retained connectivity to the goal; the earlier fault map had 1388 reachable cells and lost connectivity. These results refer to terminal maps, not a reconstruction of Nav2's live costmap.

## Candidate diagnostic experiment
Four fresh native missions cross clean/fault with standard SLAM scan matching enabled/disabled. The disabled variant retains SLAM Toolbox mapping with wheel-odometry poses; it is an odometry-dependent diagnostic control, not a recommended replacement for full SLAM or a physical robustness claim. All four use the same world, original target, watchdog, velocity gate, robot radius, collision monitor, action retry budget and acceptance criteria. No map cells are edited or cleared by the diagnostic code. The exact SLAM and Nav2 YAML files are retained in each artifact.

Capture observed occupancy grids at before_goal, stale_detected, before_retry, and terminal, when available. Each snapshot preserves metadata, source timestamp, map/costmap data, pose and goal. The approximate known-free reachability check uses the existing 0.23 m occupied-center inflation only for axis-aligned map-frame SLAM maps. Global costmap snapshots and raw topic recordings are retained separately; they are not substituted for SLAM maps. Snapshot availability depends on publisher timing.

Run locally in ROS 2 Jazzy with the documented dependencies:
```bash
xvfb-run -a -s '-screen 0 1600x900x24' bash gazebo/run_navigation.sh fault odometry_only
```

All four trials are commissioning comparisons, not statistical replication. A successful odometry-only mission would support a follow-up investigation of scan matching, but would not alone establish causality or general superiority. Failed jobs and negative evidence remain visible. Native validation pending.

## Automated cross-arm report

The read-only workflow `ablation-report.yml` runs after native navigation completes on main, or manually for a specified source run. It downloads the four named source artifacts, checks variant and mode provenance, retains missing/failed arms, and publishes JSON and Markdown summaries with action outcomes, dropped scans and map transition connectivity. It never executes downloaded code or edits source maps. Successful aggregation does not mean all four missions succeeded; individual mission and evidence status remain visible. Earlier two-arm runs will be reported as incomplete. No statistical inference is made from the four commissioning runs.
