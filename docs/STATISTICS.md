# Paired statistical protocol

Run:
```bash
python -m robotcrashlab.statistics --seed 42 --trials 100 --resamples 2000 --output results/statistics.json
python -m unittest discover -s tests -v
```

The same generated mission is executed under abort and recovery policies. The unit of resampling is a complete mission pair, not individual ticks. The reported difference is recovery minus abort, with a percentile bootstrap interval (2.5th–97.5th percentile, approximate empirical quantiles). Positive success-rate differences favor recovery; positive ticks or steps indicate higher cost, not necessarily worse performance. Durations include failures and are not time to successful completion.

The overall bootstrap resamples missions without stratification; regime-specific results resample within each regime. Small samples and deterministic or constructed regimes can produce degenerate or unstable intervals. No hypothesis test, hardware generalization, or causal claim beyond the constructed policies is implied. Report seeds, scenario distributions and all failed trials. Compare against Nav2/DynNav adapters only after their actual implementations are integrated and validated.
