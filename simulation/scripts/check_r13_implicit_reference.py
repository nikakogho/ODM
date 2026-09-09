"""Analytical one-mode step map, numerical loss, and restart checks."""
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import probe_r13_implicit_penalty as solver
from simulation.scripts import r13_penalty_jacobian_probe as jac
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); p.add_argument('--theta',type=float,default=1.); a=p.parse_args(); out=a.output
    if out.exists(): raise SystemExit('Refusing to overwrite implicit reference checks')
    out.mkdir(parents=True); rows=[]
    for dt in (1e-5,5e-6,1e-6):
        k=2.5e6; mass=np.array([.01,.1]); load=100.; x=np.array([[.1,0.,0.],[1.1+load/k+1e-6,0.,0.]]); v=np.zeros_like(x)
        rest=np.array([1.]); external=np.zeros_like(x); external[1,0]=load
        reference_q=1e-6; reference_v=0.; losses=0.; quadrature=0.; heat=0.; initial_energy=.5*k*reference_q**2
        args=(rest,mass,k,1e9,.0325,0.,1e-6,external,dt,(0,))
        errors=[]; snapshot=None
        for index in range(20):
            result=solver.step(x,v,*args,theta=a.theta); x,v,h,l,q,r,it,calls=result; heat+=h; losses+=l; quadrature+=q
            displacement=(dt*mass[1]*reference_v-a.theta*dt**2*k*reference_q)/(mass[1]+.5*a.theta*dt**2*k)
            reference_v=(displacement/dt-(1-a.theta)*reference_v)/a.theta
            reference_q+=displacement
            errors.append((abs(x[1,0]-(1.1+load/k+reference_q)),abs(v[1,0]-reference_v)))
            if index==9: snapshot=(x.copy(),v.copy())
        final_energy=.5*mass[1]*v[1,0]**2+.5*k*(x[1,0]-1.1-load/k)**2
        xr,vr=snapshot
        for _ in range(10): xr,vr,*_=solver.step(xr,vr,*args,theta=a.theta)
        rows.append({'dt':dt,'theta':a.theta,'maximum_position_error':max(e[0] for e in errors),'maximum_velocity_error':max(e[1] for e in errors),
            'numerical_loss':losses,'energy_closure':final_energy+losses-initial_energy,'quadrature_error':quadrature,'physical_friction_heat':heat,
            'restart_exact':np.array_equal(x,xr) and np.array_equal(v,vr),'pinned_position_exact':np.array_equal(x[0],np.array([.1,0.,0.]))})
    gates={'analytical_step_map':all(r['maximum_position_error']<1e-11 and r['maximum_velocity_error']<1e-7 for r in rows),
           'numerical_loss_nonnegative':all(r['numerical_loss']>=0 for r in rows),
           'energy_ledger':all(abs(r['energy_closure'])<1e-11 for r in rows),'no_invented_heat':all(r['physical_friction_heat']==0 for r in rows),
           'exact_restarts':all(r['restart_exact'] for r in rows),'fixed_endpoint':all(r['pinned_position_exact'] for r in rows)}
    report={'rows':rows,'gates':gates,'passed':all(gates.values()),'solver_sha256':hashlib.sha256(Path(solver.__file__).read_bytes()).hexdigest(),
            'jacobian_sha256':hashlib.sha256(Path(jac.__file__).read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'scope':'One linear axial mode only; no contact or body/drive qualification.'}
    (out/'summary.json').write_text(dumps(report)); print(dumps(report))
