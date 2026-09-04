from __future__ import annotations

import argparse
from copy import deepcopy
from datetime import datetime, timezone
import hashlib
import json
import math
import platform
from pathlib import Path
import sys
from typing import Any

SIMULATION_ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(SIMULATION_ROOT/"src"))
from odm_sim import stage11a_environment_structure_contacts as model  # noqa: E402

def sha(path: Path)->str: return hashlib.sha256(path.read_bytes()).hexdigest()
def clean(value: Any)->Any:
    if isinstance(value,float): return value if math.isfinite(value) else None
    if isinstance(value,dict): return {k:clean(v) for k,v in value.items()}
    if isinstance(value,(list,tuple)): return [clean(v) for v in value]
    return value
def write_json(path: Path,value: Any)->None: path.write_text(json.dumps(clean(value),indent=2,allow_nan=False)+"\n",encoding="utf-8")

def write_report(path: Path,summary: dict[str,Any])->None:
    a=summary["audit"]; cases=a["environment_cases"]; impact=a["linear_impact_benchmark"]; contacts=a["external_contacts"]
    lines=["# Stage 11A environment, structure and contacts report","",f"- Development acceptance: **{'PASS' if all(summary['acceptance'].values()) else 'FAIL'} ({sum(summary['acceptance'].values())}/{len(summary['acceptance'])})**","- Hardware prediction, support release or human-use conclusion: **NO**","","## Boundary","","The sealed Stage 10B supported-motion history and A6 attachment history are both hash-bound. Environment and structure are evaluated as a reduced overlay; these states are not yet inside the inherited 26-state integrator.","","## Analytic reductions","",f"- SDOF maximum closed-form displacement error: `{a['sdof_benchmark']['maximum_analytic_displacement_error_m']:.3e} m`.",f"- Linear impact restitution analytic/simulated/error: `{impact['analytic_restitution']:.8f}` / `{impact['simulated_restitution']:.8f}` / `{impact['restitution_error']:.3e}`.","","## Environment and structure cases",""]
    for name,row in cases.items(): lines.append(f"- `{name}`: drag `{row['drag']['magnitude_n']:.2f} N`, wall `{row['maximum_wall_deflection_m']*1000:.2f} mm`, mount `{max(row['maximum_left_mount_deflection_m'],row['maximum_right_mount_deflection_m'])*1000:.2f} mm`, lateral `{row['maximum_lateral_displacement_m']*1000:.2f} mm`.")
    lines += ["","## External contacts","",f"- Minimum modeled ground clearance: `{contacts['minimum_ground_clearance_m']*1000:.1f} mm`.",f"- Maximum wall-envelope penetration: `{contacts['maximum_wall_penetration_m']*1000:.2f} mm`.",f"- Nominal obstacle clearance: `{contacts['nominal_obstacle']['minimum_clearance_m']*1000:.1f} mm`; collision variant penetration `{contacts['collision_obstacle']['maximum_penetration_m']*1000:.1f} mm`.","","## Acceptance checks",""]+[f"- [{'x' if v else ' '}] `{k}`" for k,v in summary["acceptance"].items()]+["","## Remaining boundary",""]+[f"- {x}" for x in summary["not_modeled"]]+["","## Decision","","Passing 11A validates the reduced environmental, modal-structure and external-contact equations over the declared range. It does not validate a site, material, wall, chassis or human interface; Stage 12A must integrate these states continuously and Stage 12B must calibrate them from data."]
    path.write_text("\n".join(lines)+"\n",encoding="utf-8")

def main()->int:
    p=argparse.ArgumentParser(); p.add_argument("--scenario",type=Path,default=SIMULATION_ROOT/"scenarios"/"stage_11a_environment_structure_contacts.json"); p.add_argument("--run-id",default="candidate_environment_structure_contacts"); args=p.parse_args()
    s=model.load_scenario(args.scenario); audit,acceptance=model.analyze(s); checkpoint=model.seal_checkpoint(s,audit,acceptance); out=SIMULATION_ROOT/"results"/"stage_11a"/args.run_id; out.mkdir(parents=True,exist_ok=True); cp=out/"stage_11a_checkpoint.json"
    if checkpoint is None: cp.unlink(missing_ok=True)
    else: write_json(cp,checkpoint)
    compact=model.compact_audit(audit); summary={"scenario_id":s.raw["scenario_id"],"run_id":args.run_id,"generated_utc":datetime.now(timezone.utc).isoformat(),"platform":platform.platform(),"python":platform.python_version(),"hardware_predictive":False,"motion_authorized":False,"support_release_authorized":False,"scenario_path":str(s.source_path),"scenario_sha256":sha(s.source_path),"model_path":str(Path(model.__file__).resolve()),"model_sha256":sha(Path(model.__file__).resolve()),"dependencies":{name:{"path":str(path),"sha256":sha(path)} for name,path in s.dependency_paths.items()},"sources":deepcopy(s.raw["sources"]),"audit":compact,"acceptance":acceptance,"checkpoint_written":checkpoint is not None,"checkpoint_path":str(cp) if checkpoint else None,"not_modeled":list(s.not_modeled)}
    write_json(out/"summary.json",summary); write_json(out/"sdof_benchmark_history.json",audit["sdof_benchmark"]["samples"]); write_json(out/"environment_case_campaign.json",compact["environment_cases"]); write_json(out/"sensitivity_campaign.json",audit["sensitivity_cases"]); write_json(out/"contact_campaign.json",audit["external_contacts"]); write_json(out/"visualization_data.json",{"status":"PASS" if all(acceptance.values()) else "FAIL","environment_cases":{k:{x:v[x] for x in ("temperature_deg_c","wind_m_per_s","property_scales","drag","maximum_wall_deflection_m","maximum_left_mount_deflection_m","maximum_right_mount_deflection_m","maximum_lateral_displacement_m")} for k,v in cases.items()} if (cases:=audit["environment_cases"]) else {},"contacts":audit["external_contacts"],"motion_path":[{"time_s":r["elapsed_i2_2c_s"],"com_m":r["com_m"]} for r in s.motion_history[::5]],"acceptance":acceptance}); write_report(out/"report.md",summary); print(out); return 0 if all(acceptance.values()) else 1
if __name__=="__main__": raise SystemExit(main())
