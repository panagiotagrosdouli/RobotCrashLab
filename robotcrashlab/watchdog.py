"""Pure sensor freshness state machine, independent of the injector."""
from dataclasses import dataclass
import math

@dataclass
class Watchdog:
    timeout: float = 0.35
    recovery_samples: int = 3
    last: float | None = None
    consecutive: int = 0
    healthy: bool = False

    def __post_init__(self):
        if not math.isfinite(self.timeout) or self.timeout <= 0 or self.recovery_samples < 1:
            raise ValueError("invalid watchdog parameters")

    def observe(self, now: float):
        if not math.isfinite(now) or (self.last is not None and now < self.last):
            raise ValueError("non-monotonic receipt time")
        if self.last is None or now-self.last > self.timeout:
            self.consecutive=0
            self.healthy=False
        self.last=now
        self.consecutive+=1
        if self.consecutive>=self.recovery_samples:
            self.healthy=True

    def check(self, now: float) -> bool:
        if self.last is None or now-self.last>self.timeout:
            self.consecutive=0
            self.healthy=False
        return self.healthy
