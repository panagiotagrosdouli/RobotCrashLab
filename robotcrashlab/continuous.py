"""Continuous-state differential-drive model; not a rigid-body physics engine."""
from dataclasses import dataclass
from math import sin, cos, atan2, hypot, pi, isfinite
import argparse
import csv
import json
from pathlib import Path

DT = 0.05
RADIUS = 0.18
TRACK = 0.32
WHEEL_RADIUS = 0.075

@dataclass(frozen=True)
class Pose:
    x: float
    y: float
    yaw: float

def wrap(a):
    return (a + pi) % (2*pi) - pi

def advance(p, left, right, dt=DT):
    v = WHEEL_RADIUS * (left + right) / 2
    w = WHEEL_RADIUS * (right - left) / TRACK
    if abs(w) < 1e-10:
        return Pose(p.x + v*cos(p.yaw)*dt, p.y + v*sin(p.yaw)*dt, p.yaw)
    a = p.yaw + w*dt
    return Pose(p.x + v/w*(sin(a)-sin(p.yaw)), p.y - v/w*(cos(a)-cos(p.yaw)), wrap(a))

def clearance(p, obstacle):
    x,y,r = obstacle
    return hypot(p.x-x,p.y-y)-r-RADIUS

def segment_clearance(a, b, obstacle):
    x,y,r = obstacle
    dx,dy=b.x-a.x,b.y-a.y
    denom=dx*dx+dy*dy
    t=max(0.,min(1.,((x-a.x)*dx+(y-a.y)*dy)/denom)) if denom else 0.
    return hypot(a.x+t*dx-x,a.y+t*dy-y)-r-RADIUS

def run(regime="combined", policy="recover"):
    if regime not in ("clean","dropout","stall","block","combined") or policy not in ("abort","recover"):
        raise ValueError("unknown scenario or policy")
    p=Pose(0.,0.,0.)
    goals=[(4.,0.)]
    goal_index=0
    trace=[]
    distance=0.
    status="timeout"
    min_clearance=None
    detected=False
    obstacle=(2.,0.,0.35)
    collision=False
    for tick in range(1600):
        t=tick*DT
        active=regime in ("block","combined") and t>=2.
        dropout=regime in ("dropout","combined") and 1.<=t<2.5
        stall=regime in ("stall","combined") and 5.<=t<6.5
        fault="none"
        if dropout: fault="dropout"
        elif stall: fault="stall"
        elif active and not detected and hypot(p.x-obstacle[0],p.y-obstacle[1])<1.1:
            fault="block"
            detected=True
            if policy=="recover":
                goals=[(1.1,0.9),(2.9,0.9),(4.,0.)]
                goal_index=0
        if fault!="none" and policy=="abort":
            status="aborted"
            trace.append(dict(t=t,x=p.x,y=p.y,yaw=p.yaw,left=0.,right=0.,fault=fault,clearance=clearance(p,obstacle) if active else None))
            break
        gx,gy=goals[goal_index]
        d=hypot(gx-p.x,gy-p.y)
        if d<0.08:
            if goal_index==len(goals)-1:
                status="success"
                trace.append(dict(t=t,x=p.x,y=p.y,yaw=p.yaw,left=0.,right=0.,fault=fault,clearance=clearance(p,obstacle) if active else None))
                break
            goal_index+=1
            gx,gy=goals[goal_index]
            d=hypot(gx-p.x,gy-p.y)
        err=wrap(atan2(gy-p.y,gx-p.x)-p.yaw)
        v=min(0.35,1.3*d)*max(0.,cos(err))
        if abs(err)>0.6: v=0.
        w=max(-1.6,min(1.6,2.4*err))
        if dropout or stall: v=w=0.
        left=(v-w*TRACK/2)/WHEEL_RADIUS
        right=(v+w*TRACK/2)/WHEEL_RADIUS
        nxt=advance(p,left,right)
        if active:
            # Chord clearance minus arc sagitta is conservative over this short step.
            sag=abs(v/w)*(1-cos(w*DT/2)) if abs(w)>1e-10 else 0.
            c=segment_clearance(p,nxt,obstacle)-sag
            min_clearance=c if min_clearance is None else min(min_clearance,c)
            if c<=0:
                status="collision"; collision=True
                trace.append(dict(t=t,x=p.x,y=p.y,yaw=p.yaw,left=left,right=right,fault="collision",clearance=c))
                break
        distance+=hypot(nxt.x-p.x,nxt.y-p.y)
        p=nxt
        trace.append(dict(t=(tick+1)*DT,x=p.x,y=p.y,yaw=p.yaw,left=left,right=right,fault=fault,clearance=clearance(p,obstacle) if active else None))
    return dict(regime=regime,policy=policy,status=status,success=status=="success",collision=collision,
                path_length_m=distance,goal_error_m=hypot(4-p.x,p.y),time_s=trace[-1]["t"] if trace else 0.,
                min_clearance_m=min_clearance,trace=trace)

def render_svg(runs, out):
    # Directly derived from sampled states; no generated or invented trajectories.
    def xy(x,y): return 65+130*x,260-130*y
    s=['<svg xmlns="http://www.w3.org/2000/svg" width="680" height="420" viewBox="0 0 680 420">',
       '<rect width="680" height="420" fill="#101b2c"/>',
       '<text x="35" y="35" fill="white" font-size="21">RobotCrashLab | differential-drive simulation</text>',
       '<text x="35" y="58" fill="#a5b4c5" font-size="13">Combined fault scenario — sampled trajectory, not Gazebo</text>']
    for i in range(5):
        x,y=xy(i,0)
        s.append(f'<path d="M{x} 85V350" stroke="#334155"/><text x="{x}" y="370" fill="#a5b4c5" text-anchor="middle">{i} m</text>')
    for i in range(-0,2):
        x,y=xy(0,i)
        s.append(f'<path d="M65 {y}H585" stroke="#334155"/>')
    x,y=xy(2,0);s.append(f'<circle cx="{x}" cy="{y}" r="{.35*130}" fill="#b91c1c" stroke="#f87171"/>')
    s.append(f'<circle cx="{x}" cy="{y}" r="{.53*130}" fill="none" stroke="#f87171" stroke-dasharray="5 5"/>')
    for r,color in zip(runs,("#fbbf24","#22d3ee")):
        points=" ".join(f"{xy(q['x'],q['y'])[0]:.1f},{xy(q['x'],q['y'])[1]:.1f}" for q in r["trace"])
        s.append(f'<polyline points="{points}" fill="none" stroke="{color}" stroke-width="3"/>')
        q=r["trace"][-1];x,y=xy(q["x"],q["y"])
        s.append(f'<circle cx="{x}" cy="{y}" r="6" fill="{color}"/>')
    s.extend(['<text x="65" y="399" fill="#fbbf24">Abort policy</text><text x="270" y="399" fill="#22d3ee">Recovery policy</text>','</svg>'])
    out.write_text("\n".join(s),encoding="utf-8")

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output",type=Path,default=Path("results/continuous"))
    a=parser.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    results=[run(g,p) for g in ("clean","dropout","stall","block","combined") for p in ("abort","recover")]
    summary=[{k:v for k,v in r.items() if k!="trace"} for r in results]
    (a.output/"summary.json").write_text(json.dumps(summary,indent=2)+"\n")
    for r in results:
        with (a.output/f"{r['regime']}_{r['policy']}.csv").open("w",newline="") as f:
            writer=csv.DictWriter(f,fieldnames=["t","x","y","yaw","left","right","fault","clearance"])
            writer.writeheader();writer.writerows(r["trace"])
    render_svg([r for r in results if r["regime"]=="combined"],a.output/"trajectory.svg")
    print(json.dumps(summary,indent=2))
    if not all(r["success"] and not r["collision"] for r in results if r["policy"]=="recover"):
        raise SystemExit("recovery acceptance gate failed")

if __name__=="__main__":
    main()
