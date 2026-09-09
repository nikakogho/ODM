"""Slow radial pulse about a solved equilibrium; no powered-body claim."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import probe_r13_implicit_penalty as solver
from simulation.src.odm_sim import r13_penalty_contact as contact
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True)
    p.add_argument('--fixture',type=Path,default=ROOT/'simulation/results/r13-capstan-equilibrium-polished/summary.json')
    p.add_argument('--timesteps',type=float,nargs='+',default=[.001,.0005])
    p.add_argument('--theta',type=float,default=.5); p.add_argument('--mu',type=float,default=.2)
    p.add_argument('--epsilon',type=float,default=1e-6)
    p.add_argument('--amplitude',type=float,default=100.); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite smooth-response evidence')
    a.output.mkdir(parents=True)
    source=a.fixture
    fixtures=json.loads(source.read_text())['rows']; rows=[]
    for fixture in fixtures:
        for dt in a.timesteps:
            x=np.array(fixture['positions']); initial=x.copy(); v=np.zeros_like(x); rest=np.array(fixture['reference_lengths'])
            if fixture['free_force_residual_N']>=1e-7: raise ValueError('Unqualified initial equilibrium')
            mass=np.zeros(len(x)); mass[:-1]+=.5*.015*rest; mass[1:]+=.5*.015*rest; mass[[0,-1]]+=.01
            radial=x.copy(); radial[:,2]=0.; radial/=np.linalg.norm(radial,axis=1)[:,None]
            weights=mass.copy(); weights[[0,-1]]=0.; weights/=sum(weights)
            duration=.01; count=round(duration/dt); initial_energy=sum(contact.evaluate(x,rest,2.5e6,1e9,.0325)[1:3])
            heat=0.; work=0.; quadrature=0.; numerical=0.; trace=[]; saved=None; failure=None; restart=False
            start=time.perf_counter()
            try:
                for index in range(count):
                    force=a.amplitude*np.sin(np.pi*(index+.5)*dt/duration)**2*weights[:,None]*radial
                    before=x.copy()
                    x,v,h,l,q,r,it,calls=solver.step(x,v,rest,mass,2.5e6,1e9,.0325,a.mu,a.epsilon,force,dt,pinned=(0,len(x)-1),theta=a.theta)
                    heat+=h; work+=np.sum(force*(x-before)); quadrature+=q; numerical+=l
                    energy=.5*np.sum(mass[:,None]*v*v)+sum(contact.evaluate(x,rest,2.5e6,1e9,.0325)[1:3])
                    trace.append({'time':(index+1)*dt,'maximum_displacement_m':float(np.max(np.linalg.norm(x-initial,axis=1))),
                         'maximum_speed_m_s':float(np.max(np.linalg.norm(v,axis=1))),'friction_heat_J':heat,'external_work_J':work,
                         'energy_closure_J':energy+heat+numerical-work-initial_energy,'numerical_kinetic_loss_J':numerical,'quadrature_error_J':quadrature,'force_residual_N':r})
                    if index+1==count//2: saved=(x.copy(),v.copy())
                elapsed=time.perf_counter()-start; xr,vr=saved
                for index in range(count//2,count):
                    force=a.amplitude*np.sin(np.pi*(index+.5)*dt/duration)**2*weights[:,None]*radial
                    xr,vr,*_=solver.step(xr,vr,rest,mass,2.5e6,1e9,.0325,a.mu,a.epsilon,force,dt,pinned=(0,len(x)-1),theta=a.theta)
                restart=np.array_equal(x,xr) and np.array_equal(v,vr)
            except Exception as exc: failure=str(exc); elapsed=time.perf_counter()-start
            row={'mesh':fixture['mesh'],'dt':dt,'duration':duration,'theta':a.theta,'mu':a.mu,'epsilon_m_s':a.epsilon,'amplitude_N':a.amplitude,'elapsed_with_possible_JIT_s':elapsed,'failure':failure,'restart_exact':restart,
                 'trace':trace,'final_positions':x,'final_velocity':v}
            rows.append(row); (a.output/'partial.json').write_text(dumps({'rows':rows})); print(dumps({key:value for key,value in row.items() if key not in ('trace','final_positions','final_velocity')}),flush=True)
    (a.output/'summary.json').write_text(dumps({'rows':rows,'fixture_sha256':hashlib.sha256(source.read_bytes()).hexdigest(),
        'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'solver_sha256':hashlib.sha256(Path(solver.__file__).read_bytes()).hexdigest(),
        'scope':'Fixed endpoints and fixed cylinder; authored total radial pulse about frictionless equal-tension equilibrium. No unequal-load holding, moving capstan or supported body.'}))
