"""Cheap nonlinear 1D control screen; not a drivetrain/hardware qualification."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import time
import numpy as np
from scipy.integrate import solve_ivp
from scripts import n10_pi_control as control,n10_absolute_schedule as timing


def simulate(p,*,mass=120.,fraction=.06,travel=.4,substep=.001,inertia_mass=None,acceleration_mass=None):
    profile=timing.Schedule(motion_duration_s=1.5,settle_s=.9);memory=control.Memory(0.)
    q=0.;v=0.;rows=[];peak_force=0.
    for k in range(281):
        t=k*.01;target,velocity,acc=profile.target(t,0.,travel)
        memory=memory.update(p,t,q-target,active=t>=profile.motion_start)
        rows.append(dict(t=t,q=q,v=v,error=q-target,integral=memory.integral_N))
        if k==280:break
        if t<profile.motion_start:continue
        def rhs(time,y):
            nonlocal peak_force
            target,velocity,acc=profile.target(float(time),0.,travel)
            f=control.force(p,memory,mass=mass,position_error=y[0]-target,velocity_error=y[1]-velocity,acceleration=acc,acceleration_mass=acceleration_mass)
            f=max(-3000.,min(3000.,f));peak_force=max(peak_force,abs(f))
            net=f-fraction*abs(f)*np.tanh(y[1]/(.05695392875*.01))
            return [y[1],(mass*9.81+net)/(mass if inertia_mass is None else inertia_mass)]
        sol=solve_ivp(rhs,(t,t+.01),[q,v],method='Radau',rtol=1e-8,atol=1e-11,max_step=substep)
        if not sol.success:raise RuntimeError('Control screening integration failed')
        q,v=map(float,sol.y[:,-1])
    tail=rows[-21:]
    return dict(passed=all(abs(r['error'])<.005 and abs(r['v'])<.01 for r in tail),mass_kg=mass,fraction=fraction,travel_m=travel,
        inertia_mass_kg=inertia_mass,acceleration_mass_kg=acceleration_mass,
        final_error_m=q-travel,final_speed_m_s=v,peak_force_N=peak_force,peak_integral_N=max(abs(r['integral']) for r in rows),history=rows)


def run(output,*,inertia_mass=None,acceleration_mass=None,gains=(2000.,4000.,8000.,16000.)):
    if output.exists():raise ValueError('Fresh controller screen required')
    began=time.perf_counter();output.mkdir(parents=True);cases=[]
    for ki in gains:
        p=control.Parameters(ki_N_m_s=ki);rows=[]
        for fraction in (0.,.06,.12):
            for travel in (-.4,.4):
                if time.perf_counter()-began>120:raise RuntimeError('Control screening review budget')
                rows.append(simulate(p,fraction=fraction,travel=travel,inertia_mass=inertia_mass,acceleration_mass=acceleration_mass))
        cases.append(dict(parameters=asdict(p),passed=all(r['passed'] for r in rows),cases=rows))
    result=dict(candidates=cases,elapsed_s=time.perf_counter()-began,hardware_safe=False,
        sources={str(Path(p)):hashlib.sha256(Path(p).read_bytes()).hexdigest() for p in (__file__,control.__file__,timing.__file__)},
        scope='Collapsed single-mass screening only. No elastic cable, current, backlash, rotor modes, actuator or sensor qualification.')
    (output/'summary.json').write_text(json.dumps(result,indent=2,allow_nan=False),encoding='utf-8')
    print([{**{k:v for k,v in c.items() if k!='cases'},'cases':[{k:v for k,v in r.items() if k!='history'} for r in c['cases']]} for c in cases],flush=True);return result


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);p.add_argument('--inertia-mass',type=float);p.add_argument('--acceleration-mass',type=float);p.add_argument('--gains',type=float,nargs='+',default=(2000.,4000.,8000.,16000.));a=p.parse_args();run(a.output,inertia_mass=a.inertia_mass,acceleration_mass=a.acceleration_mass,gains=a.gains)
