from collections import deque
from dataclasses import dataclass, asdict
import json

Cell = tuple[int, int]

def path(start: Cell, goal: Cell, size: tuple[int,int], blocked: set[Cell]):
    def valid(p): return 0 <= p[0] < size[0] and 0 <= p[1] < size[1] and p not in blocked
    if not valid(start) or not valid(goal): return None
    q = deque([start]); prev = {start: None}
    while q:
        x,y = q.popleft(); p=(x,y)
        if p == goal:
            out=[]
            while p is not None: out.append(p); p=prev[p]
            return out[::-1]
        for n in ((x+1,y),(x,y+1),(x-1,y),(x,y-1)):
            if valid(n) and n not in prev: prev[n]=p; q.append(n)
    return None

@dataclass(frozen=True)
class Scenario:
    size: tuple[int,int]=(7,3)
    start: Cell=(0,1)
    goal: Cell=(6,1)
    fault_cell: Cell=(3,1)
    fault_step: int=2
    limit: int=40


def run(s: Scenario, recovery: bool, inject: bool=True):
    if s.fault_step < 0 or s.limit < 1: raise ValueError('invalid timing')
    known=set(); physical=set(); trace=[s.start]; p=s.start; detections=0; replans=0
    for step in range(s.limit):
        if p==s.goal: break
        if inject and step>=s.fault_step and s.fault_cell != p: physical.add(s.fault_cell)
        route=path(p,s.goal,s.size,known)
        if not route or len(route)<2: break
        n=route[1]
        if n in physical:
            detections+=1; known.add(n)
            if not recovery: break
            replans+=1; continue
        p=n; trace.append(p)
    return {'success':p==s.goal,'steps':len(trace)-1,'detections':detections,'replans':replans,'trace':trace}


def benchmark():
    s=Scenario()
    return {f'{condition}_{policy}':run(s,policy=='replan',condition=='fault') for condition in ('clean','fault') for policy in ('stop','replan')}

def main(): print(json.dumps(benchmark(),indent=2))
