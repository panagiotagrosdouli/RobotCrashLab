# Scheduled fault benchmark

The synthetic model supports persistent or temporary cell blockages, sensor dropout and actuator stall. Fault schedules are fixed in discrete time and identical for paired policies.

Run `python -m robotcrashlab.sweep --seed 42 --trials 100 --output results/sweep.json`.

Five regimes are interleaved by trial index: clean, blockage, sensor dropout, actuator stall, combined. A seeded generator varies grid width, start lane, blockage location and transient fault durations. The abort policy stops when it detects the first fault. The recovery policy replans around detected blocks and waits during dropout or stall. Results include all trials, traces, event timestamps, success and duration.

## Limitations

This constructed experiment favors a recovery policy over the deliberately weak abort baseline; it cannot establish superiority over Nav2 recovery behaviors. Fault diagnosis is idealized; no noisy observations, actual ROS topics, dynamics, real sensor failures, or physical safety evidence are included. A finite permanent timeout is counted as failure. Known obstacles are retained even after a temporary blockage ends, which can create false no-route outcomes. Timing is in abstract simulator ticks. More realistic navigation baselines and independent scenarios are needed before publication.

## Next validation gates

- Compare against stronger restart and periodic-replanning baselines.
- Add native ROS 2 simulation-only topic adapters with provenance.
- Validate on independent Gazebo worlds and compare real Nav2 actions.
