# Sensor-triggered Nav2 pause/resume candidate

## Recorded failure
Run 50030198836 / artifact 17105051494: the scan relay received 284 scans and dropped 19. The mission observed stale and restored health, but Nav2 aborted (status 6, error 208) after repeated GridBased planning failures. The measured displacement was 0.438107 m and terminal map error 1.359968 m. The optimizer reported failure to compute a path. This is separate from the prior TF error 102. [Raw artifact](https://github.com/panagiotagrosdouli/RobotCrashLab/actions/runs/50030198836/artifacts/17105051494).

## Candidate
During an active goal, the mission independently observes the watchdog health state. On the first stale event, request cancellation once. Only after a confirmed terminal cancellation and at least 0.8 seconds of healthy recent scans with available localization and active lifecycle servers can the same goal be submitted again. The original TF-abort fallback remains; the total attempt budget is two and time budget 100 seconds. Unacknowledged or nonterminal cancellation cannot trigger a new goal. The independent velocity watchdog and Nav2 collision monitor remain enabled. The injector's schedule is not read by the mission. Record pause request, cancellation acknowledgement and action result for every attempt. No action acceptance threshold is relaxed.

This is a commissioning candidate, not a confirmed improvement. A stale event may occur after the retry budget has been exhausted; the independent velocity gate remains the protective mechanism. Compare with the prior configuration under identical worlds and schedules. No hardware safety or collision-free guarantee.
