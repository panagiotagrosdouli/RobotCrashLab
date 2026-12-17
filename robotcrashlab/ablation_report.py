"""Summarize the four native SLAM commissioning arms without hiding failures."""
import argparse
import json
from pathlib import Path

ARMS = {
    "native-navigation-clean": ("clean", "scan_matching"),
    "native-navigation-fault": ("fault", "scan_matching"),
    "native-navigation-clean-odometry-only": ("clean", "odometry_only"),
    "native-navigation-fault-odometry-only": ("fault", "odometry_only"),
}

def load(path):
    if not path.is_file():
        return None
    data=json.loads(path.read_text())
    if not isinstance(data,dict):
        raise ValueError(f"{path.name}: expected JSON object")
    return data

def summarize_arm(folder, mode, variant):
    result={"mode":mode,"variant":variant,"state":"missing","mission_passed":None,
            "evidence_passed":None,"snapshots":[]}
    if not folder.is_dir():
        return result
    try:
        mission=load(folder/"mission.json")
        receipt=load(folder/"evidence_receipt.json")
        gate=load(folder/"gate.json")
        recorded=(folder/"slam_variant.txt").read_text().strip() if (folder/"slam_variant.txt").is_file() else None
        result["state"]="incomplete"
        if mission is None:return result
        if recorded!=variant or mission.get("slam_variant")!=variant:
            raise ValueError("SLAM variant provenance mismatch")
        if receipt is not None and receipt.get("mode")!=mode:
            raise ValueError("evidence mode mismatch")
        if gate is not None and mode=="clean" and gate.get("dropped")!=0:
            raise ValueError("clean run contained injected drops")
        result["world_variant"]=mission.get("world_variant","legacy")
        if (folder/"world_variant.txt").is_file() and (folder/"world_variant.txt").read_text().strip()!=result["world_variant"]:
            raise ValueError("world variant provenance mismatch")
        result["mission_passed"]=mission.get("passed") is True
        result["evidence_passed"]=receipt.get("passed") is True if receipt is not None else None
        result["state"]="passed" if result["mission_passed"] and result["evidence_passed"] else "failed"
        attitude=load(folder/"attitude_audit.json")
        result["max_tilt_deg"]=attitude.get("max_tilt_deg") if attitude else None
        result.update(status=mission.get("status"),error=mission.get("error"),
                      reason=mission.get("reason"),displacement_m=mission.get("truth_displacement_m"),
                      map_goal_error_m=mission.get("map_goal_error_m"),known_cells=mission.get("known_map_cells"),
                      stale_seen=mission.get("stale_seen"),resumed=mission.get("resumed"),
                      attempt_count=len(mission.get("attempts",[])),
                      dropped_scans=gate.get("dropped") if gate else None)
        for snapshot in mission.get("map_snapshots",[]):
            c=snapshot.get("connectivity")
            result["snapshots"].append({"label":snapshot.get("label"),"t":snapshot.get("t"),
                "connected":c.get("connected") if c else None,
                "reachable_cells":c.get("reachable_cells") if c else None,
                "occupied_cells":c.get("occupied_cells") if c else None,
                "slam_grid_recorded":(folder/"map_snapshots"/f"{snapshot.get('label')}_slam.json").is_file(),
                "costmap_recorded":(folder/"map_snapshots"/f"{snapshot.get('label')}_global_costmap.json").is_file()})
    except (ValueError,TypeError,KeyError,OSError) as exc:
        result.update(state="invalid",reason=str(exc),mission_passed=None,evidence_passed=None)
    return result

def summarize(root,run_id):
    arms=[summarize_arm(root/name,*labels) for name,labels in ARMS.items()]
    return {"source_run_id":str(run_id),"scope":"four commissioning runs; no statistical replication or causal claim",
            "expected_arms":4,"passed_arms":sum(a["state"]=="passed" for a in arms),
            "all_arms_observed":all(a["state"] in ("passed","failed") for a in arms),"arms":arms}

def markdown(report):
    def val(v):
        if v is None:return "—"
        if isinstance(v,bool):return "yes" if v else "no"
        if isinstance(v,float):return f"{v:.4f}"
        return str(v).replace("|","\\|").replace("\n"," ")
    lines=["# Native SLAM ablation results","",f"Source run: {report['source_run_id']}. {report['scope']}.","",
           "| Mode | SLAM | State | Action status | Error | Displacement (m) | Map error (m) | Dropped scans | Attempts |",
           "|---|---|---|---:|---:|---:|---:|---:|---:|"]
    for a in report["arms"]:
        lines.append("| "+" | ".join(val(a.get(k)) for k in ("mode","variant","state","status","error","displacement_m","map_goal_error_m","dropped_scans","attempt_count"))+" |")
    lines+=["","## Transition snapshots","","| Mode | SLAM | Event | Time (s) | Connected | Reachable cells | SLAM grid | Global costmap |","|---|---|---|---:|---|---:|---|---|"]
    for a in report["arms"]:
        for s in a["snapshots"]:
            lines.append("| "+" | ".join([val(a["mode"]),val(a["variant"])]+[val(s.get(k)) for k in ("label","t","connected","reachable_cells","slam_grid_recorded","costmap_recorded")])+" |")
    lines+=["","Missing or invalid evidence is retained explicitly. A successful action alone does not count as a passed arm.",""]
    return "\n".join(lines)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("artifacts",type=Path);p.add_argument("--run-id",required=True);p.add_argument("--output",type=Path,required=True)
    a=p.parse_args();a.output.mkdir(parents=True,exist_ok=True)
    report=summarize(a.artifacts,a.run_id)
    (a.output/"ablation.json").write_text(json.dumps(report,indent=2)+"\n")
    (a.output/"ablation.md").write_text(markdown(report))
    print(markdown(report))
    if not report["all_arms_observed"]:raise SystemExit(1)
if __name__=="__main__":main()
