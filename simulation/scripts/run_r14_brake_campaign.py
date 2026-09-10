"""Faults in continuous wound-drum transfer, with independent output brake."""
import argparse
from dataclasses import replace
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim.r14_transfer_1d import Parameters
from simulation.scripts.run_r14_winding_campaign import run
from simulation.scripts.run_regression import manifest


def main():
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True)
    p.add_argument('--dt',type=float,default=.0001);p.add_argument('--only',nargs='+')
    p.add_argument('--automatic-hold',action='store_true')
    a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    base=Parameters(winding_width=.08,output_inertia=.0006,retrieval_tail_force=.5,dt=a.dt,
                    drive_off_time=12.,output_brake_start=12.,output_brake_capacity=10.,automatic_hold_brake=a.automatic_hold)
    cases={'power-loss':base,'power-loss-clutch-open':replace(base,clutch_open_time=12.),
           'weak-output-brake':replace(base,clutch_open_time=12.,output_brake_capacity=2.),
           'early-disconnect':replace(base,drive_off_time=.5,clutch_open_time=.5,output_brake_start=.5)}
    if a.only and set(a.only)-cases.keys(): p.error('Unknown case')
    before=manifest();a.output.mkdir(parents=True);rows=[]
    for name,parameters in cases.items():
        if a.only and name not in a.only:continue
        row=run(parameters,15.)
        row['expected_retained_100n']=name in ('power-loss','power-loss-clutch-open')
        row['expectation_pass']=row['transferred']==row['expected_retained_100n']
        (a.output/(name+'.json')).write_text(json.dumps(row,indent=2,allow_nan=False))
        rows.append(dict(name=name,**{k:v for k,v in row.items() if k not in ('frames','parameters')}))
        print(json.dumps(dict(name=name,final_tension=row['final_tension_n'],passed=row['expectation_pass'] and row['numerical_pass'])),flush=True)
    report=dict(rows=rows,source_manifest=before,sources_unchanged=before==manifest(),hardware_predictive=False,
                scope='Fixed-fixture output-brake fault benchmark, not vertical descent of a person')
    report['passed']=report['sources_unchanged'] and all(r['expectation_pass'] and r['numerical_pass'] for r in rows)
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report['passed'] else 1

if __name__=='__main__':raise SystemExit(main())
