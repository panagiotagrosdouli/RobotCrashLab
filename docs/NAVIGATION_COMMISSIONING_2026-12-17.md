# Navigation commissioning: recorded failure and corrective experiment

## Observed outcome (run 50028319429, head a21f86f)

Fault-mode job received a real Nav2 action result: status 6 (aborted), error 102. Gazebo model displacement 0.598243733 m, final map error 1.071204576 m, known cells 6559, 36 scans, 193 feedback messages. Stale and resumed flags were false. The acceptance gate failed. The MP4 contained no finalized moov atom; the artifact contains a partial MCAP and raw logs, not a validated video or completed bag.

The controller log records: requested transform time 5.304 s, latest available time 5.300 s, followed by "Unable to transform goal pose into costmap frame." The clean job retained separate logs and no completed mission report. The window list contained RViz titled "gazebo/navigation.rviz* - RViz" and "Gazebo Sim"; matching the generic word gazebo could select RViz twice.

- [Fault run artifact](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50028319429/artifacts/17103371359)
- [Clean run artifact](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50028319429/artifacts/17103571142)

## Candidate corrections, not verified outcomes

1. Configure SLAM Toolbox restamp_tf, 50 Hz TF publication and a 0.5 s transform timeout; configure MPPI and costmap transform tolerance. Restamping preserves the latest mapping transform during dropout; it does not create new mapping observations. The independent command watchdog still gates motion on received scans.
2. Bound MPPI linear speed during commissioning to reduce the distance traversed before detecting interruption.
3. Identify distinct windows by excluding RViz from the Gazebo title matcher.
4. Capture Matroska first, then remux to MP4 and inspect the actual recording; do not mark a partial recording as success.
5. Keep existing mission and evidence gates unchanged; record action error text.

References: [SLAM Toolbox restamp_tf configuration](https://github.com/SteveMacenski/slam_toolbox/blob/ros2/config/mapper_params_online_async.yaml); [Jazzy MPPI configuration](https://docs.nav2.org/jazzy/configuration_and_development/configuration_guide/controller_plugins/mppi_controller/configuring_mppic/).
