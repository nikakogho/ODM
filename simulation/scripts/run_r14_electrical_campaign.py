"""Continuous actual-current transfer campaign; fixed acceptance gates."""
import argparse
from dataclasses import replace,asdict
import json
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[2];sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r14_electrical_transfer as j
from simulation.src.odm_sim import r14_transfer_1d as t
from simulation.src.odm_sim import r30_winding_inputs as inputs
from simulation.scripts.run_regression import manifest


def run(m,duration):
    s=j.initial(m);p=m.transfer;peak=peak_i=0.;frames=[]
    for n in range(round(duration/p.dt)):
        s=j.step(m,s);a=s.mechanical
        tension=t.loads(p,a,a.x,a.v,a.paid,a.u,a.drive_u)[0]
        peak=max(peak,tension);peak_i=max(peak_i,abs(s.electrical[0]))
        if n%max(1,round(.01/p.dt))==0 or n==round(duration/p.dt)-1:
            frames.append(dict(time=a.tick*p.dt,x=a.x,paid=a.paid,u=a.u,tension=tension,
                               current=s.electrical[0],motor_omega=s.electrical[1],bus=s.electrical[3]))
    return dict(model=asdict(m),final=asdict(s),final_tension_n=tension,peak_tension_n=peak,peak_current_a=peak_i,
                transferred=a.captured and abs(tension-p.target_tension)<2. and abs(a.u)<.01,
                numerical_pass=s.maximum_energy_residual<.01 and a.maximum_energy_residual<.01,
                frames=frames)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    parser.add_argument('--dt',type=float,default=.0001);parser.add_argument('--only',nargs='+')
    args=parser.parse_args()
    if args.output.exists():parser.error('Refusing overwrite')
    base=j.from_inputs(inputs.reference());base=replace(base,transfer=replace(base.transfer,dt=args.dt,drive_off_time=12.,output_brake_start=12.))
    cases={'isolation':base,'isolation-clutch-open':replace(base,transfer=replace(base.transfer,clutch_open_time=12.)),
           'weak-output-brake':replace(base,transfer=replace(base.transfer,clutch_open_time=12.,output_brake_capacity=2.)),
           'early-isolation':replace(base,transfer=replace(base.transfer,drive_off_time=.5,clutch_open_time=.5,output_brake_start=.5))}
    if args.only and set(args.only)-cases.keys():parser.error('Unknown case')
    before=manifest();args.output.mkdir(parents=True);rows=[]
    for name,m in cases.items():
        if args.only and name not in args.only:continue
        row=run(m,15.);row['name']=name;row['expected_retained_100n']=name in ('isolation','isolation-clutch-open')
        row['expectation_pass']=row['transferred']==row['expected_retained_100n']
        (args.output/(name+'.json')).write_text(json.dumps(row,indent=2,allow_nan=False))
        rows.append({k:v for k,v in row.items() if k not in ('model','frames')})
        print(json.dumps({k:row[k] for k in ('name','final_tension_n','peak_current_a','expectation_pass','numerical_pass')}),flush=True)
    report=dict(rows=rows,source_manifest=before,sources_unchanged=before==manifest(),hardware_predictive=False)
    report['passed']=report['sources_unchanged'] and all(r['numerical_pass'] and r['expectation_pass'] for r in rows)
    (args.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report['passed'] else 1


if __name__=='__main__':raise SystemExit(main())
