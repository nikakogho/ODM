"""Winding-storage transfer screen; not a closed distributed-line model."""
import argparse
from dataclasses import asdict,replace
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r14_transfer_1d as t
from simulation.scripts.run_regression import manifest


def run(p,duration):
    s=t.initial(p); frames=[]; peak=0.; started=time.perf_counter()
    for tick in range(round(duration/p.dt)):
        s=t.step(p,s)
        tension=t.loads(p,s,s.x,s.v,s.paid,s.u,s.drive_u)[0]; peak=max(peak,tension)
        if tick%max(1,round(.01/p.dt))==0:
            frames.append(dict(**asdict(s),tension=tension,radius=t.geometry(p,s.paid)[0]))
    final=t.loads(p,s,s.x,s.v,s.paid,s.u,s.drive_u)[0]
    return dict(parameters=asdict(p),final=asdict(s),final_tension_n=final,peak_tension_n=peak,
                capture_s=s.capture_tick*p.dt if s.captured else None,
                transferred=s.captured and abs(final-p.target_tension)<2 and abs(s.u)<.01,
                numerical_pass=s.maximum_energy_residual<.01,elapsed_s=time.perf_counter()-started,frames=frames)


def main():
    parser=argparse.ArgumentParser();parser.add_argument('--output',type=Path,required=True)
    args=parser.parse_args()
    if args.output.exists(): parser.error('Refusing overwrite')
    args.output.mkdir(parents=True); before=manifest(); rows=[]
    for name,j in (('low-inertia',.0006),('high-inertia',.006)):
        pair=[]
        for dt in (.0001,.00002):
            p=t.Parameters(winding_width=.08,output_inertia=j,retrieval_tail_force=.5,dt=dt)
            row=run(p,20.); (args.output/f'{name}-{dt}.json').write_text(json.dumps(row,indent=2,allow_nan=False))
            pair.append(row)
        a,b=pair
        errors=dict(position_m=abs(a['final']['x']-b['final']['x']),paid_m=abs(a['final']['paid']-b['final']['paid']),
                    peak_tension_n=abs(a['peak_tension_n']-b['peak_tension_n']),
                    capture_s=abs(a['capture_s']-b['capture_s']) if a['capture_s'] is not None and b['capture_s'] is not None else None)
        gates=dict(numerical=all(r['numerical_pass'] for r in pair),position=errors['position_m']<.002,
                   paid=errors['paid_m']<.002,peak=errors['peak_tension_n']<2,
                   outcome=a['transferred']==b['transferred'],
                   capture=(a['capture_s'] is None and b['capture_s'] is None) or (errors['capture_s'] is not None and errors['capture_s']<=.001))
        row=dict(name=name,coarse={k:v for k,v in a.items() if k!='frames'},fine={k:v for k,v in b.items() if k!='frames'},
                 errors=errors,gates=gates,passed=all(gates.values()))
        rows.append(row);print(json.dumps(dict(name=name,gates=gates,transferred=b['transferred'])),flush=True)
    report=dict(rows=rows,source_manifest=before,sources_unchanged=before==manifest(),hardware_predictive=False,
                scope='Fixed-fixture wound-storage control volume; free-line material energy is a signed boundary port, not resolved distributed dynamics')
    report['passed']=report['sources_unchanged'] and all(r['passed'] for r in rows)
    (args.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report['passed'] else 1

if __name__=='__main__': raise SystemExit(main())
