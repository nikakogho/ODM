"""Reproduce supported controller counterexamples without changing gates."""
import argparse
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.run_e04_campaign import inputs, specs, run_case
from simulation.scripts.audit_e_series import accept
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r24_control import ControlWorld

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--dt',type=float,default=.0005); p.add_argument('--only',nargs='+')
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    before=manifest()
    c=inputs.validate(json.loads((ROOT/'simulation/scenarios/e02_supported_reference.json').read_text()))
    d,x,eyes,_=inputs.p.prepare_reference(inputs.p.load_inputs(inputs.p.ROOT/'scenarios/stage_12a1_shared_timeline.json'))
    cases={r[0]:r for stage in ('E04','E05') for r in specs(stage,c)}
    if a.only and set(a.only)-cases.keys(): p.error('Unknown case')
    a.output.mkdir(parents=True); rows=[]
    for name,c,fault,at in cases.values():
        if a.only and name not in a.only: continue
        print('Run '+name,flush=True)
        row=run_case(d,x,eyes,c,name,fault,at,a.dt,ControlWorld)
        row['acceptance']=accept(row)
        (a.output/(name+'.json')).write_text(json.dumps(row,indent=2,allow_nan=False))
        rows.append({k:v for k,v in row.items() if k not in ('frames','samples')})
        print(json.dumps(dict(name=name,failure=row['failure'],acceptance=row['acceptance'])),flush=True)
    report=dict(rows=rows,source_manifest=before,sources_unchanged=before==manifest(),hardware_predictive=False)
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report['sources_unchanged'] and all(r['execution_completed'] for r in rows) else 1

if __name__=='__main__': raise SystemExit(main())
