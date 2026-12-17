# Published demo evidence audit

Run `python -m robotcrashlab.demo_audit docs/demo --output results/fault-audit.json`. If the clean demo manifest has been published, repeat with docs/demo-clean.

Checks every published manifest hash and every overlapping receipt hash, validates trace time order, extracts endpoint displacement from sampled Gazebo truth, and retains the original mission and receipt outcomes. A failed trial with intact files remains a failed trial. The audit neither replays the ROS bag nor decodes video, and it cannot independently authenticate the original run; missing receipt-only files are explicitly reported. Use the original CI artifacts for complete evidence.

The failed LiDAR demo is intentionally preserved. The clean native Nav2 success is separately documented in CLEAN_NAVIGATION_PASS.md. Neither establishes successful recovery under LiDAR dropout.
