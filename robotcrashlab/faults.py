"""Deterministic, discrete-time fault scheduling for synthetic experiments."""
from dataclasses import dataclass
from typing import Optional
from .core import Cell, path

@dataclass(frozen=True)
class Fault:
    kind: str
    start: int
    duration: Optional[int] = None
    cell: Optional[Cell] = None

    def __post_init__(self):
        if self.kind not in {"block", "sensor_dropout", "actuator_stall"}:
            raise ValueError("unknown fault kind")
        if self.start < 0 or (self.duration is not None and self.duration < 1):
            raise ValueError("invalid fault timing")
        if (self.kind == "block") != (self.cell is not None):
            raise ValueError("only block faults require a cell")

    def active(self, tick: int) -> bool:
        return tick >= self.start and (self.duration is None or tick < self.start + self.duration)

@dataclass(frozen=True)
class Mission:
    size: Cell
    start: Cell
    goal: Cell
    faults: tuple[Fault, ...] = ()
    limit: int = 100

    def __post_init__(self):
        if min(self.size) < 1 or self.limit < 1:
            raise ValueError("invalid mission dimensions or limit")
        for cell in (self.start, self.goal, *(f.cell for f in self.faults if f.cell is not None)):
            if not (0 <= cell[0] < self.size[0] and 0 <= cell[1] < self.size[1]):
                raise ValueError("cell outside grid")

def execute(mission: Mission, policy: str) -> dict:
    """Compare abort-on-fault with replan/wait under the same fault schedule.

    Dropout suppresses motion commands; actuator stall prevents displacement.
    A healthy sensor reports the next cell's occupancy, not the entire map.
    Previously observed blocks are retained (conservative, possibly stale map).
    """
    if policy not in {"abort", "recover"}:
        raise ValueError("unknown policy")
    p = mission.start
    known: set[Cell] = set()
    trace = [p]
    events = []
    ticks = 0
    replans = 0
    status = "timeout"
    for tick in range(mission.limit):
        if p == mission.goal:
            status = "success"
            break
        ticks = tick + 1
        active = [f for f in mission.faults if f.active(tick)]
        blocked = {f.cell for f in active if f.kind == "block"}
        kinds = {f.kind for f in active}
        if "sensor_dropout" in kinds:
            reason = "sensor_dropout"
        else:
            route = path(p, mission.goal, mission.size, known)
            if not route or len(route) < 2:
                status = "no_route"
                break
            nxt = route[1]
            if nxt in blocked:
                reason = "block"
                known.add(nxt)
                if policy == "recover":
                    replans += 1
            elif "actuator_stall" in kinds:
                reason = "actuator_stall"
            else:
                p = nxt
                trace.append(p)
                continue
        events.append({"tick": tick, "kind": reason})
        if policy == "abort":
            status = "aborted"
            break
    if p == mission.goal:
        status = "success"
    return {"success": status == "success", "status": status, "ticks": ticks,
            "steps": len(trace) - 1, "replans": replans, "events": events, "trace": trace}
