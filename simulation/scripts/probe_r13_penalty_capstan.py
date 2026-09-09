"""Explicit conservative-normal contact alternative; physical parameters provisional."""
import argparse
import hashlib
import json
from pathlib import Path
import sys
import time
import numpy as np
from numba import njit
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.src.odm_sim import r13_penalty_contact as contact
from simulation.src.odm_sim.r13_reporting import dumps
from simulation.scripts.run_regression import manifest


@njit(cache=False)
def advance(x,v,heat,steps,rest,mass,ea,stiffness,radius,mu,force,dt):
    residual=0.; iterations=0
    for _ in range(steps):
        x,v,loss,r,it=contact.step(x,v,rest,mass,ea,stiffness,radius,mu,force,dt)
        heat+=loss; residual=max(residual,r); iterations=max(iterations,it)
    return x,v,heat,residual,iterations


@njit(cache=False)
def advance_warm(x,v,warm,heat,steps,rest,mass,ea,stiffness,radius,mu,force,dt):
    residual=0.; iterations=0
    for _ in range(steps):
        x,v,warm,loss,r,it=contact.step_warm(x,v,warm,rest,mass,ea,stiffness,radius,mu,force,dt)
        heat+=loss; residual=max(residual,r); iterations=max(iterations,it)
    return x,v,warm,heat,residual,iterations


def run(mesh,fraction,duration,stiffness,out,use_warm=False):
    path=ROOT/f'simulation/results/r13-fixed-material-capstan-chunked/turns-6.0-mesh-{mesh}-initial.json'
    initial=json.loads(path.read_text()); c=initial['cable']; x0=np.array(c['points']); rest=np.array(c['reference_lengths'])
    mass=np.array(c['payload_masses']); mass[:-1]+=.5*c['density']*rest; mass[1:]+=.5*c['density']*rest
    force=np.array(initial['external_force']); count=20*int(np.ceil(duration/(fraction*min(rest)/np.sqrt(c['ea']/c['density']))/20)); dt=duration/count
    args=(rest,mass,c['ea'],stiffness,.0325,.2,force,dt)
    x=x0.copy(); v=np.zeros_like(x); heat=0.; first=contact.evaluate(x,*args[:1],c['ea'],stiffness,.0325)
    energy0=first[1]+first[2]; warm=np.zeros((2,len(rest),3))
    if use_warm: advance_warm(x.copy(),v.copy(),warm.copy(),heat,1,*args)
    else: advance(x.copy(),v.copy(),heat,1,*args)  # compile outside timing
    trace=[]; start=time.perf_counter(); saved=None
    for i in range(21):
        f,axial,normal,_,_,normal_force=contact.evaluate(x,rest,c['ea'],stiffness,.0325)
        energy=.5*np.sum(mass[:,None]*v*v)+axial+normal
        trace.append({'time':i*count//20*dt,'speed':float(max(np.linalg.norm(v,axis=1))),'normal_contacts':int(np.count_nonzero(normal_force)),
                      'axial_energy':axial,'contact_energy':normal,'friction_heat':heat,
                      'energy_residual':energy+heat-np.sum(force*(x-x0))-energy0})
        if i==20: break
        if use_warm: x,v,warm,heat,residual,iterations=advance_warm(x,v,warm,heat,count//20,*args)
        else: x,v,heat,residual,iterations=advance(x,v,heat,count//20,*args)
        trace[-1].update(friction_residual=residual,friction_iterations=iterations)
        if i==9: saved=(x.copy(),v.copy(),heat); saved_warm=warm.copy()
        if not np.all(np.isfinite(x)) or not np.all(np.isfinite(v)): raise RuntimeError('nonfinite state')
    elapsed=time.perf_counter()-start
    if use_warm: xr,vr,wr,hr,_,_=advance_warm(saved[0],saved[1],saved_warm,saved[2],count//2,*args)
    else: xr,vr,hr,_,_=advance(*saved,count//2,*args); wr=warm
    return {'mesh':mesh,'fraction':fraction,'duration':duration,'steps':count,'dt':dt,'elapsed_s':elapsed,
            'restart_exact':np.array_equal(xr,x) and np.array_equal(vr,v) and np.array_equal(wr,warm) and hr==heat,
            'trace':trace,'final_positions':x,'final_velocity':v,'mass':sum(mass),
            'fixture_sha256':hashlib.sha256(path.read_bytes()).hexdigest()}


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--duration',type=float,default=1e-4)
    p.add_argument('--stiffness',type=float,default=1e9); p.add_argument('--warm',action='store_true'); a=p.parse_args(); out=a.output
    if out.exists(): raise SystemExit('Refusing to overwrite penalty probe')
    if not np.isfinite(a.duration) or a.duration<=0 or not np.isfinite(a.stiffness) or a.stiffness<=0: raise SystemExit('Invalid positive input')
    out.mkdir(parents=True); before=manifest(); rows=[]
    (out/'inputs.json').write_text(dumps({'source_manifest':before,'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'contact_stiffness_per_reference_length_N_m2':a.stiffness,'duration':a.duration,'warm_numerical_guesses':a.warm,
        'scope':'Infinite fixed cylinder side contact, no rope self-contact, no bending, provisional normal stiffness. Not integrated drive/body.'}))
    for mesh in (32,64):
        for fraction in (.1,.05):
            try: row=run(mesh,fraction,a.duration,a.stiffness,out,a.warm); row['failure']=None
            except Exception as exc: row={'mesh':mesh,'fraction':fraction,'failure':str(exc)}
            rows.append(row); (out/'partial.json').write_text(dumps({'rows':rows})); print(dumps({k:v for k,v in row.items() if k not in ('trace','final_positions','final_velocity')}),flush=True)
    (out/'summary.json').write_text(dumps({'rows':rows,'sources_unchanged':before==manifest(),'R13_complete':False}))
