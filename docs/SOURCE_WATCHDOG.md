# Source timestamp fault benchmark

The existing receipt-time watchdog is compared with a new source-age and strictly increasing source timestamp gate. Synthetic messages use a common clock, with clean jitter, dropout, replay, delayed and reordered traffic.

```bash
python -m robotcrashlab.source_watchdog --seeds 30 --steps 160
python -m unittest discover -s tests -v
```

All rows and telemetry are retained. The labels designate injected regimes, not individual unsafe measurements. Report enabled ticks during a fault, disabled ticks outside faults (including commissioning and recovery), detection latency and recovery latency. A null latency is explicitly retained for non-detection; do not silently discard failures. A real ROS 2 integration must address source/receipt clock synchronization, clock resets, sequence resets, duplicate timestamps, sensor-specific rate, and independent motion/contact validation. No real-robot safety guarantee is asserted.

## Strict invalid-arrival policy and prior evidence

The original 30-seed-per-regime benchmark ([run 50029901849](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50029901849)) passed 32 tests and evaluated 150 paired scenarios. Receipt-only detected dropout in 30/30 cases but missed replay, delay and reordered regimes. The permissive source gate detected dropout, replay and delay in 30/30 each but missed reordered traffic in 30/30. For the reordered regime, alternating acceptable and stale packets kept the permissive gate healthy. Its purpose was to tolerate rejected packets when valid fresh measurements remained available.

A third policy, `strict_source`, latches health false on any invalid arrival (stale, future, non-monotonic or non-finite timestamp) and requires three accepted packets to resume. It retains the original two comparison policies. This is an intentionally conservative availability-versus-integrity tradeoff, not a universal improvement. The benchmark now excludes never-detected cases from recovery-latency summaries; a policy that never stops must not get credit for zero recovery latency. A synchronized synthetic clock is still assumed. The 0.20 s source-age limit and 0.35 s receipt timeout differ, so dropout latency is not an isolated comparison of timestamp information.

The third policy and new metrics require fresh CI validation. No change has been made to native ROS control or the pending Nav2 recovery experiment.
