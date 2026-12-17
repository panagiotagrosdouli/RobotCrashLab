# Recorded sensor timing replay

Source: [AaltoML/magnetic-data](https://github.com/AaltoML/magnetic-data/tree/b45da3bc7ab623fdef6e01247021daebf7983f29), Solin, Kok, Wahlström, Schön and Särkkä (2018), *Modeling and interpolation of the ambient magnetic field by Gaussian processes*, IEEE Transactions on Robotics 34(4), 1112–1127, [DOI](https://doi.org/10.1109/TRO.2018.2830326).

Replay the original published postprocessed sample timings (Invensense, three sequences) with artificial 4 ms receipt latency and fault labels during the second quarter. The 70 ms receipt timeout and 40 ms maximum source age are illustrative, not calibrated safety thresholds. The script compares receipt-only, permissive source-aware and strict invalid-arrival monitors. Checks are at recorded sampling slots, not a continuous asynchronous controller. Reports include input hashes, actual timing statistics, enabled fault slots and observed detection/recovery latencies. The timing data are real recorded measurements; network arrivals and faults are simulated. No claim of actual packet loss, physical recovery or external closed-loop validation.

`python -m robotcrashlab.recorded_timing`
