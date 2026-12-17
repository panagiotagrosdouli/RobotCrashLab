"""Pure readiness logic for real native simulator telemetry."""
import math

class StartupProbe:
    def __init__(self):
        self.counts={k:0 for k in ("clock","odom","scan","pose","tf")}
        self.clock_first=None
        self.clock_last=None
        self.clock_regressions=0

    def observe(self,key,stamp_ns=None):
        if key not in self.counts:raise ValueError("unknown stream")
        if key=="clock":
            if not isinstance(stamp_ns,int) or stamp_ns<0:raise ValueError("invalid clock")
            if self.clock_first is None:self.clock_first=stamp_ns
            if self.clock_last is not None and stamp_ns<self.clock_last:self.clock_regressions+=1
            self.clock_last=stamp_ns
        self.counts[key]+=1

    def result(self):
        delta=(self.clock_last-self.clock_first) if self.clock_first is not None else 0
        ready=delta>=500000000 and self.clock_regressions==0 and all(self.counts[k]>=3 for k in self.counts)
        return dict(passed=ready,counts=dict(self.counts),clock_advance_s=delta/1e9,
                    clock_regressions=self.clock_regressions)
