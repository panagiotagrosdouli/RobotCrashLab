"""Paired synthetic scenario sweep; all trials are retained."""
import argparse
import json
import random
from pathlib import Path
from statistics import mean
from .faults import Fault, Mission, execute

def sweep(seed: int = 42, trials: int = 100) -> dict:
    if trials < 1:
        raise ValueError("trials must be positive")
    rng = random.Random(seed)
    rows = []
    for i in range(trials):
        width = rng.randint(7, 15)
        lane = rng.randint(1, 3)
        x = rng.randint(2, width - 2)
        kind = ("clean", "block", "sensor_dropout", "actuator_stall", "combined")[i % 5]
        faults = []
        if kind in {"block", "combined"}:
            faults.append(Fault("block", x - 1, cell=(x, lane)))
        if kind in {"sensor_dropout", "combined"}:
            faults.append(Fault("sensor_dropout", 1, rng.randint(1, 4)))
        if kind in {"actuator_stall", "combined"}:
            faults.append(Fault("actuator_stall", 5, rng.randint(1, 4)))
        mission = Mission((width, 5), (0, lane), (width-1, lane), tuple(faults))
        rows.append({"trial": i, "regime": kind, "size": mission.size, "start": mission.start,
                     "goal": mission.goal, "faults": [vars(f) for f in faults],
                     "abort": execute(mission, "abort"), "recover": execute(mission, "recover")})
    def summarize(group):
        return {p: {"success_rate": mean(r[p]["success"] for r in group),
                    "mean_ticks_all": mean(r[p]["ticks"] for r in group),
                    "successes": sum(r[p]["success"] for r in group),
                    "trials": len(group)} for p in ("abort", "recover")}
    return {"scope": "synthetic constructed grid scenarios, not physical measurements",
            "seed": seed, "trials": trials, "overall": summarize(rows),
            "regimes": {k: summarize([r for r in rows if r["regime"] == k])
                        for k in sorted({r["regime"] for r in rows})}, "rows": rows}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--trials", type=int, default=100)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = sweep(args.seed, args.trials)
    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(json.dumps(result, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({k: v for k,v in result.items() if k != "rows"}, indent=2))

if __name__ == "__main__":
    main()
