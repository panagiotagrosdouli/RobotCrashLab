# Phase 3 — mixed-validity sensor traffic

A periodic monitor counts rejected or absent samples in a sliding six-slot window and combines the quality threshold with the existing timestamp and freshness gate. This is intentionally a separate offline policy: the caller must supply one observation slot per expected sampling interval. Compare receipt-only, source-aware, and windowed policies on the same 30 seeds and five existing fault regimes.

```bash
python -m robotcrashlab.quality_gate --seeds 30 --steps 160
```

All failed detections and raw traces are retained. The labels describe the injected regime, not physical collision risk. The window introduces startup and recovery delay, which must be reported alongside detection improvements. Real integration requires rate-aware slots, synchronized clocks, clock reset handling, and native mission evaluation; do not claim a hardware safety guarantee. This experiment does not modify the Gazebo or Nav2 controllers.
