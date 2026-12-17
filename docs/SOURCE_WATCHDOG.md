# Source timestamp fault benchmark

The existing receipt-time watchdog is compared with a new source-age and strictly increasing source timestamp gate. Synthetic messages use a common clock, with clean jitter, dropout, replay, delayed and reordered traffic.

```bash
python -m robotcrashlab.source_watchdog --seeds 30 --steps 160
python -m unittest discover -s tests -v
```

All rows and telemetry are retained. The labels designate injected regimes, not individual unsafe measurements. Report enabled ticks during a fault, disabled ticks outside faults (including commissioning and recovery), detection latency and recovery latency. A null latency is explicitly retained for non-detection; do not silently discard failures. A real ROS 2 integration must address source/receipt clock synchronization, clock resets, sequence resets, duplicate timestamps, sensor-specific rate, and independent motion/contact validation. No real-robot safety guarantee is asserted.
