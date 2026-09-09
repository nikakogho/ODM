"""Retain bounded shared gear/circuit scenarios and numerical comparisons."""
import argparse
from dataclasses import asdict
import json
from pathlib import Path
import sys
import time
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r08_geared_circuit as g
from simulation.scripts.run_regression import manifest


def run(name,dt,duration):
    m=g.Model(); s=g.State()
    if name=='backdrive': s=g.State(motor_omega=80,output_omega=5)
    base=g.accounted(m,s); max_residual=0.; frames=[]; peak_current=0.; peak_bus=s.bus
    start=time.perf_counter()
    for tick in range(round(duration/dt)):
        t=tick*dt
        duty=.15*min(1.,t/.1); load=1.
        if name=='backdrive': duty=0.; load=-2.
        s=g.step(m,s,duty,load,dt,contactor=not(name=='battery-open' and t>=.5),
                 motor_isolated=name=='motor-isolated' and t>=.5,
                 force_dump=name=='backdrive')
        max_residual=max(max_residual,abs(g.accounted(m,s)-base))
        peak_current=max(peak_current,abs(s.current)); peak_bus=max(peak_bus,s.bus)
        if tick%max(1,round(.005/dt))==0: frames.append(asdict(s))
    frames.append(asdict(s))
    return dict(name=name,dt=dt,duration=duration,parameters=asdict(m),final=asdict(s),
                maximum_energy_residual_j=max_residual,peak_abs_current_a=peak_current,peak_bus_v=peak_bus,
                elapsed_s=time.perf_counter()-start,frames=frames,hardware_predictive=False)


def main():
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True)
    a=p.parse_args()
    if a.output.exists(): p.error('Refusing overwrite')
    before=manifest(); a.output.mkdir(parents=True); rows=[]
    for name in ('powered','battery-open','motor-isolated','backdrive'):
        pair=[]
        for dt in (1e-4,5e-5):
            row=run(name,dt,2.)
            (a.output/f'{name}-{dt}.json').write_text(json.dumps(row,indent=2,allow_nan=False))
            pair.append(row)
        coarse,fine=pair
        diff={key:abs(coarse['final'][key]-fine['final'][key]) for key in ('current','motor_omega','output_omega','mesh_deflection','bus','ocv')}
        # Predeclared numerical gates; no useful-duty acceptance is asserted.
        gates=dict(energy=max(r['maximum_energy_residual_j'] for r in pair)<1e-5,
                   current=diff['current']<.01,motor_speed=diff['motor_omega']<.01,
                   output_speed=diff['output_omega']<.01,deflection=diff['mesh_deflection']<1e-5,
                   bus=diff['bus']<.01,ocv=diff['ocv']<.001,
                   bms_same=coarse['final']['bms_open']==fine['final']['bms_open'])
        result=dict(name=name,gates=gates,passed=all(gates.values()),differences=diff,
                    coarse={k:v for k,v in coarse.items() if k not in ('frames','parameters')},
                    fine={k:v for k,v in fine.items() if k not in ('frames','parameters')})
        rows.append(result); print(json.dumps(dict(name=name,passed=result['passed'],gates=gates)),flush=True)
    report=dict(rows=rows,source_manifest=before,sources_unchanged=before==manifest(),hardware_predictive=False)
    report['passed']=report['sources_unchanged'] and all(r['passed'] for r in rows)
    (a.output/'summary.json').write_text(json.dumps(report,indent=2,allow_nan=False))
    return 0 if report['passed'] else 1

if __name__=='__main__': raise SystemExit(main())
