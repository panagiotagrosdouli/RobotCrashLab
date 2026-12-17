"""Offline occupancy-map connectivity audit. No map editing or robot commands."""
import argparse
from collections import deque
import json
import math
from pathlib import Path

def read_pgm(path):
    # The mission writer emits P5, three header lines and 8-bit pixels.
    with Path(path).open("rb") as f:
        if f.readline().strip()!=b"P5":raise ValueError("expected mission-export P5")
        width,height=map(int,f.readline().split())
        if f.readline().strip()!=b"255":raise ValueError("expected 8-bit PGM")
        raw=f.read()
    if width<=0 or height<=0 or len(raw)!=width*height:raise ValueError("invalid PGM size")
    return [list(raw[y*width:(y+1)*width]) for y in range(height-1,-1,-1)]

def cell_at(xy,meta):
    r=meta["resolution"];ox,oy=meta["origin"]
    return (math.floor((xy[0]-ox)/r),math.floor((xy[1]-oy)/r))

def evaluate(grid,resolution,start,goal,radius):
    """Four-neighbor known-free graph, occupied cell-center inflation.

    Unknown cells are excluded as transit cells, not additionally inflated.
    This is an offline approximation, not the live Nav2 costmap.
    """
    if not grid or not grid[0] or not math.isfinite(radius) or radius<0 or not math.isfinite(resolution) or resolution<=0:
        raise ValueError("invalid grid, radius or resolution")
    h,w=len(grid),len(grid[0])
    if any(len(row)!=w for row in grid):raise ValueError("ragged grid")
    occupied={(x,y) for y,row in enumerate(grid) for x,v in enumerate(row) if v<205}
    free={(x,y) for y,row in enumerate(grid) for x,v in enumerate(row) if v==254}
    n=math.ceil(radius/resolution)
    offsets=[(dx,dy) for dx in range(-n,n+1) for dy in range(-n,n+1)
             if math.hypot(dx,dy)*resolution<=radius]
    blocked={(x+dx,y+dy) for x,y in occupied for dx,dy in offsets}
    allowed=free-blocked
    def describe(cell):
        x,y=cell
        return {"cell":list(cell),"pixel":grid[y][x] if 0<=x<w and 0<=y<h else None,
                "allowed":cell in allowed,
                "nearest_occupied_center_m":min((math.hypot(x-a,y-b)*resolution for a,b in occupied),default=None)}
    seen={start} if start in allowed else set()
    queue=deque(seen)
    while queue:
        x,y=queue.popleft()
        for p in ((x+1,y),(x-1,y),(x,y+1),(x,y-1)):
            if p in allowed and p not in seen:
                seen.add(p);queue.append(p)
    return dict(radius_m=radius,start=describe(start),goal=describe(goal),
                connected=goal in seen,reachable_cells=len(seen),allowed_cells=len(allowed),
                occupied_cells=len(occupied),unknown_cells=sum(v==205 for row in grid for v in row))

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("folder",type=Path)
    p.add_argument("--goal",nargs=2,type=float,required=True,metavar=("X","Y"))
    p.add_argument("--radius",nargs="+",type=float,default=[0.,.18,.23,.30,.42])
    p.add_argument("--output",type=Path)
    a=p.parse_args()
    meta=json.loads((a.folder/"map.json").read_text())
    mission=json.loads((a.folder/"mission.json").read_text())
    trace=[r["map_xy"] for r in mission["trace"] if r.get("map_xy") is not None]
    if not trace:raise ValueError("missing localization trace")
    grid=read_pgm(a.folder/"map.pgm")
    if len(grid)!=meta["height"] or len(grid[0])!=meta["width"]:raise ValueError("map metadata mismatch")
    result=dict(scope="terminal SLAM occupancy map; not live costmap or collision proof",start_map_xy=trace[-1],
                goal_map_xy=a.goal,status=mission.get("status"),error=mission.get("error"),
                radii=[evaluate(grid,meta["resolution"],cell_at(trace[-1],meta),cell_at(a.goal,meta),r) for r in a.radius])
    if a.output:a.output.write_text(json.dumps(result,indent=2)+"\n")
    print(json.dumps(result,indent=2))
if __name__=="__main__":main()
