# Experimental protocol

## Hypothesis
Does online replanning improve task completion when a previously traversable cell becomes blocked?

## Pilot model
A deterministic 4-neighbor grid simulator injects a route blockage at a specified step. The robot discovers blocked cells only when attempting a move. A stop-on-fault baseline is compared with BFS replanning, using identical maps and fault timing.

## Metrics and baselines
Report completion, executed steps, fault detections, and replans for paired fault and clean runs. The constructed scenario is intentionally small; blocked moves are abstract failures, not physical collision tests.

## Evidence boundary
The bundled deterministic example is a mechanism check, not a population estimate. Unit tests check algorithm behavior, not physical performance. For a confirmatory study, freeze scenario distributions and seeds before evaluation, use paired conditions, report all failures, and report uncertainty intervals over independent scenarios. Do not tune on test scenarios.

## Future work
1. Add ROS 2 Jazzy topic-level fault adapters and Gazebo worlds.
2. Add sensor dropout, delay and actuator slip models with provenance.
3. Run paired Nav2 / DynNav recovery trials and export ROS bags.
