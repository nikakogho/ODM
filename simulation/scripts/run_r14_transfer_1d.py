"""One state from toy launch through ideal capture and tension transfer."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r14_transfer_1d as m
from simulation.scripts.run_regression import manifest

def run(p,duration):
    ticks=round(duration/p.dt)
    if abs(ticks*p.dt-duration)>1e-10: raise ValueError('Whole steps required')
    s=m.initial(p); stride=max(1,round(.01/p.dt)); rows=[]; peak=0.; start=time.perf_counter()
    for _ in range(ticks):
        s=m.step(p,s)
        tension=m.loads(p,s,s.x,s.v,s.paid,s.u,s.drive_u)[0]; peak=max(peak,tension)
        if s.tick%stride==0:
            rows.append(dict(time_s=s.tick*p.dt,**asdict(s),tension_n=tension,stored_m=p.available_length-s.paid))
    return dict(parameters=asdict(p),state=asdict(s),frames=rows,peak_tension_n=peak,
                elapsed_s=time.perf_counter()-start,capture_time_s=s.capture_tick*p.dt if s.captured else None,
                final_tension_n=tension,numerical_gate=s.maximum_energy_residual<=.01,
                transferred=s.captured and abs(tension-p.target_tension)<=2. and abs(s.u)<.01,
                hardware_predictive=False,scope='Fixed fixture, ideal 1D receiver, massless elastic line, prescribed torque source; not supported human or full R14/R15')

def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True);p.add_argument('--dt',type=float,default=.0001);p.add_argument('--duration',type=float,default=20.)
    a=p.parse_args()
    if a.output.exists():p.error('Refusing overwrite')
    before=manifest(); report=run(m.Parameters(dt=a.dt),a.duration)
    report.update(source_manifest=before,sources_unchanged=before==manifest())
    a.output.mkdir(parents=True);(a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    print(json.dumps({k:v for k,v in report.items() if k not in ('frames','source_manifest','parameters')}))
    return 0 if report['sources_unchanged'] and report['numerical_gate'] and report['transferred'] else 1

if __name__=='__main__':raise SystemExit(main())
