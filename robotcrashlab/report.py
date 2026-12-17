"""Build a self-contained HTML telemetry report from an actual mission JSON."""
import argparse
import html
import json
import math
from pathlib import Path

def points(trace,key):
    out=[]
    for row in trace:
        p=row.get(key)
        if isinstance(p,(list,tuple)) and len(p)>=2 and all(isinstance(v,(int,float)) and math.isfinite(v) for v in p[:2]):
            out.append((p[0],p[1]))
    return out

def trajectory(trace):
    truth=points(trace,"truth")
    odom=points(trace,"odom")
    allp=truth+odom
    if not allp:return '<p>No valid trajectory samples in the supplied report.</p>'
    minx=min(p[0] for p in allp);maxx=max(p[0] for p in allp)
    miny=min(p[1] for p in allp);maxy=max(p[1] for p in allp)
    scale=min(620/max(.5,maxx-minx),220/max(.5,maxy-miny))
    def path(seq):
        return " ".join(f"{55+(x-minx)*scale:.2f},{270-(y-miny)*scale:.2f}" for x,y in seq)
    return ('<svg viewBox="0 0 730 320" role="img" aria-label="Measured truth and odometry trajectories">'
            '<rect x="30" y="20" width="670" height="270" rx="8" fill="#eef2f6"/>'
            f'<polyline points="{path(truth)}" stroke="#0369a1" stroke-width="3" fill="none"/>'
            f'<polyline points="{path(odom)}" stroke="#b45309" stroke-width="2" fill="none" stroke-dasharray="6 4"/>'
            '<text x="35" y="310" fill="#0369a1">Gazebo truth</text><text x="180" y="310" fill="#b45309">Wheel odometry</text></svg>')

def render(data,video=False):
    if not isinstance(data,dict) or not isinstance(data.get("trace"),list):raise ValueError("mission JSON must contain a trace list")
    trace=data["trace"]
    fields=["reason","status","error","truth_displacement_m","map_goal_error_m","known_map_cells","scan_count","feedback_count","stale_seen","resumed"]
    def fmt(v):
        if v is None:return "Unavailable"
        if isinstance(v,float):return f"{v:.4f}"
        return str(v)
    metrics="".join(f'<div class="metric"><small>{html.escape(k.replace("_"," "))}</small><strong>{html.escape(fmt(data.get(k)))}</strong></div>' for k in fields)
    state="PASS" if data.get("passed") is True else "FAIL / UNVERIFIED"
    rows="".join("<tr>"+"".join(f"<td>{html.escape(fmt(r.get(k)))}</td>" for k in ("t","healthy","scans","truth","odom"))+"</tr>" for r in trace)
    media='<video controls preload="metadata" src="mission.mp4"></video>' if video else '<p>Actual simulator video was not available alongside this report.</p>'
    return f"""<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>RobotCrashLab mission report</title>
<style>body{{margin:0;background:#f4f6fa;color:#17233a;font:16px system-ui}}main{{max-width:1000px;margin:auto;padding:28px}}header{{border-bottom:1px solid #cbd5e1}}h1{{font-size:30px}}.grid{{display:grid;grid-template-columns:repeat(auto-fit,minmax(180px,1fr));gap:12px}}.metric,section{{background:white;border:1px solid #dce3eb;border-radius:10px;padding:16px}}.metric small{{display:block;color:#526174}}.metric strong{{display:block;margin-top:8px;font-size:20px}}section{{margin-top:20px}}svg,video{{width:100%;max-height:650px}}table{{border-collapse:collapse;width:100%;font-size:13px}}td,th{{padding:8px;border-bottom:1px solid #ddd;text-align:left}}.scroll{{max-height:400px;overflow:auto}}</style>
<main><header><p>RobotCrashLab / Native mission telemetry</p><h1>{state}</h1><p>Generated exclusively from the supplied mission JSON. A failed or incomplete mission remains visible.</p></header><section><h2>Mission metrics</h2><div class="grid">{metrics}</div></section><section><h2>Recorded trajectories</h2>{trajectory(trace)}<p>Coordinates are plotted in their original respective frames; no alignment or accuracy claim is implied.</p></section><section><h2>Simulator screen recording</h2>{media}</section><section><h2>Raw sampled telemetry</h2><div class="scroll"><table><thead><tr><th>Time (s)</th><th>LiDAR healthy</th><th>Scans</th><th>Truth</th><th>Odometry</th></tr></thead><tbody>{rows}</tbody></table></div></section></main></html>"""
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("mission",type=Path);p.add_argument("--output",type=Path);a=p.parse_args()
    out=a.output or a.mission.with_name("report.html")
    data=json.loads(a.mission.read_text())
    out.write_text(render(data,(out.parent/"mission.mp4").is_file()),encoding="utf-8")
if __name__=="__main__":main()
