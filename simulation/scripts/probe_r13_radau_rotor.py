"""Fixed-macro-clock fully coupled regularized six-turn contact campaign."""
import argparse
from dataclasses import asdict
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts.r13_radau_rotor import Model
from simulation.scripts.run_regression import manifest
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--banded',action='store_true')
    p.add_argument('--fixture',type=Path,default=ROOT/'simulation/results/r13-capstan-refined-leads/summary.json')
    p.add_argument('--rtols',type=float,nargs='+',default=[1e-6,1e-8]); p.add_argument('--macro-step',type=float,default=.001)
    p.add_argument('--duration',type=float,default=.01); p.add_argument('--epsilon',type=float,default=1e-6)
    p.add_argument('--pulse-duration',type=float)
    p.add_argument('--torque',type=float,default=5.); p.add_argument('--case-budget',type=float,default=180.); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing overwrite')
    a.output.mkdir(parents=True); before=manifest(); rows=[]
    for fixture in json.loads(a.fixture.read_text())['rows']:
        x=np.array(fixture['positions']); rest=np.array(fixture['reference_lengths']); mass=np.zeros(len(x))
        mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
        model=Model(rest,mass,epsilon=a.epsilon,pinned=(0,len(x)-1)); n=x.size
        for rtol in a.rtols:
            y=np.r_[x.ravel(),np.zeros(n+4)]; initial=y.copy(); e0=model.energy(y)
            count=round(a.duration/a.macro_step); dt=a.duration/count; trace=[]; saved=None; failure=None; restart=False
            stats={'nfev':0,'njev':0,'nlu':0,'internal_steps':0}; start=time.perf_counter()
            pulse_duration=a.duration if a.pulse_duration is None else a.pulse_duration
            torque=lambda t:a.torque*np.sin(np.pi*t/pulse_duration)**2 if t<=pulse_duration else 0.
            try:
                for index in range(count):
                    y,solution=model.step(y,index*dt,dt,torque,rtol,deadline=start+a.case_budget,banded=a.banded)
                    for key in ('nfev','njev','nlu'): stats[key]+=getattr(solution,key)
                    stats['internal_steps']+=len(solution.t)-1
                    for k in range(1,len(solution.t)):
                        state=solution.y[:,k]; xx,vv,ww=model.unpack(state); energy=model.energy(state)+state[-2]-state[-1]-e0
                        trace.append({'time':solution.t[k],'angle_rad':state[2*n],'omega_rad_s':ww,
                                      'maximum_displacement_m':float(np.max(np.linalg.norm(xx-x,axis=1))),
                                      'heat_J':state[-2],'shaft_work_J':state[-1],'energy_closure_J':energy,'quadrature_J':0.})
                        if abs(energy)>1e-7+1e-4*abs(state[-1]): raise RuntimeError('Radau physical energy-closure gate failed')
                    if index+1==count//2: saved=y.copy()
                    (a.output/'progress.json').write_text(dumps({'mesh':fixture['mesh'],'rtol':rtol,'phase':'forward','completed_macros':index+1,'total_macros':count,'elapsed_s':time.perf_counter()-start}))
                elapsed=time.perf_counter()-start; resumed=saved
                for index in range(count//2,count):
                    resumed,_=model.step(resumed,index*dt,dt,torque,rtol,banded=a.banded)
                    (a.output/'progress.json').write_text(dumps({'mesh':fixture['mesh'],'rtol':rtol,'phase':'restart','completed_macros':index+1-count//2,'total_macros':count-count//2,'elapsed_s':time.perf_counter()-start}))
                restart=np.array_equal(y,resumed)
            except Exception as exc: failure=str(exc); elapsed=time.perf_counter()-start
            xx,vv,ww=model.unpack(y)
            row={'mesh':fixture['mesh'],'dt':dt,'rtol':rtol,'duration':a.duration,'pulse_duration':pulse_duration,'amplitude_Nm':a.torque,'epsilon':a.epsilon,
                 'failure':failure,'restart_exact':restart,'elapsed_s':elapsed,'total_with_restart_s':time.perf_counter()-start,
                 'angle':y[2*n],'omega':ww,'trace':trace,'final_positions':xx,'final_velocity':vv,'final_state':y,'statistics':stats}
            rows.append(row); (a.output/'partial.json').write_text(dumps({'rows':rows})); print(dumps({k:v for k,v in row.items() if k not in ('trace','final_positions','final_velocity','final_state')}),flush=True)
    (a.output/'summary.json').write_text(dumps({'rows':rows,'source_manifest':before,'sources_unchanged':before==manifest(),
        'fixture_sha256':hashlib.sha256(a.fixture.read_bytes()).hexdigest(),'method':'radau-regularized','banded':a.banded,
        'scope':'Fixed cylinder carrier; exact restart only at declared macro boundaries, no internal-integrator restart claim. Numerical damping is not physical heat; quadrature_J=0 supplies no compensating ledger.'}))
