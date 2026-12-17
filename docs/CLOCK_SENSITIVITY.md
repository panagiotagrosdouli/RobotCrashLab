# Clock mismatch sensitivity

Recorded AaltoML sample timings from the earlier replay are perturbed with artificial offsets of -50, -20, 0, +20 and +50 ms and drift of 0 or 100 ppm. The strict timestamp monitor sees a hypothetical 4 ms receipt latency. A second condition subtracts the known injected static offset; this is an oracle comparison, not an implemented synchronization estimator. Report rejection and disabled rates even on fault-free sensor traffic. This characterizes a major deployment limitation; it is not evidence that real clocks have these errors or that correction is available on hardware.

Run `python -m robotcrashlab.clock_sensitivity`. Source commit and hashes are preserved in results.
