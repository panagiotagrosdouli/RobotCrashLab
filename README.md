# RobotCrashLab — Failure and Recovery Benchmark

A minimal fault-injection and navigation recovery benchmark.

**Status: v0.2 CPU-only research baseline.** The executable experiments use synthetic data, not physical robot measurements. No scientific novelty, hardware performance, or general safety guarantee is asserted.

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

## Next milestones (not implemented)

1. Add ROS 2 Jazzy topic-level fault adapters and Gazebo worlds.
2. Add sensor dropout, delay and actuator slip models with provenance.
3. Run paired Nav2 / DynNav recovery trials and export ROS bags.

## Contributing

Report reproducible issues with Python version, exact command and observed output. Do not equate synthetic results with real-world validation.

## License

MIT.

## Scheduled multi-fault benchmark

Run `python -m robotcrashlab.sweep --seed 42 --trials 100 --output results/sweep.json` to compare abort and recovery policies across five paired synthetic regimes (clean, blockage, dropout, stall, combined). See [scope and protocol](docs/FAULT_BENCHMARK.md). This is not a ROS 2 or physical robot experiment.
