"""Analytical rotor impulse, evolving momentum, heat and exact restart checks."""
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_rotating_contact_reference as model
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite rotating reference')
    a.output.mkdir(parents=True); rows=[]
    for speed in (-10.,0.,10.):
        for normal in (0.,.1,1000.):
            radius=.0325; x=np.array([[radius,0.,0.],[radius,0.,.01]]); v=np.zeros_like(x)
            mass=np.array([.1,.1]); inertia=.002; dt=.001; mu=.2
            result=model.impulse(x,v,speed,mass,inertia,np.array([[1.,0.,0.]]),np.array([0.]),np.array([normal]),mu,dt)
            mobility=1/mass[0]+radius**2/inertia; slip=-radius*speed
            expected=-np.sign(slip)*min(abs(slip)/mobility,mu*normal*dt)
            expected_heat=-expected*slip-.5*mobility*expected**2
            rows.append({'kind':'analytic','speed':speed,'normal':normal,'impulse_error':abs(result[2][0,1]-expected),
                         'heat_error':abs(result[3]-expected_heat),'residual':result[4],
                         'angular_momentum_error':abs(mass[0]*radius*result[0][0,1]+inertia*result[1]-inertia*speed)})
    for dt in (2e-8,1e-8,5e-9):
        x=np.array([[.032,-.01,0.],[.032,.01,.001]]); initial=x.copy(); v=np.zeros_like(x); mass=np.array([.01,.01]); rest=np.array([.01999])
        inertia=.002; angle=0.; omega=2.; heat=0.; maximum_residual=0.; saved=None
        args=(rest,mass,inertia,2.5e6,1e9,.0325,.2,np.zeros_like(x),0.,dt)
        initial_energy=sum(model.contact.evaluate(x,rest,2.5e6,1e9,.0325)[1:3])+.5*inertia*omega**2
        initial_momentum=inertia*omega; count=round(2e-7/dt)
        for index in range(count):
            x,v,angle,omega,h,r,it=model.step(x,v,angle,omega,*args); heat+=h; maximum_residual=max(maximum_residual,r)
            if index+1==count//2: saved=(x.copy(),v.copy(),angle,omega,heat)
        final_energy=sum(model.contact.evaluate(x,rest,2.5e6,1e9,.0325)[1:3])+.5*inertia*omega**2+.5*np.sum(mass[:,None]*v*v)
        angular=np.sum(mass*(x[:,0]*v[:,1]-x[:,1]*v[:,0]))+inertia*omega
        xr,vr,ar,wr,hr=saved
        for _ in range(count-count//2): xr,vr,ar,wr,h,*_=model.step(xr,vr,ar,wr,*args); hr+=h
        rows.append({'kind':'evolving','dt':dt,'duration':count*dt,'angle':angle,'omega':omega,'friction_heat_J':heat,
                     'energy_closure_J':final_energy+heat-initial_energy,'angular_momentum_error':abs(angular-initial_momentum),
                     'residual':maximum_residual,'restart_exact':np.array_equal(x,xr) and np.array_equal(v,vr) and angle==ar and omega==wr and heat==hr})
    gates={'analytical_impulses':all(r.get('impulse_error',0)<1e-13 and r.get('heat_error',0)<1e-13 for r in rows),
           'angular_momentum':all(r['angular_momentum_error']<1e-13 for r in rows),
           'converged_friction':all(r['residual']<1e-12 for r in rows),
           'exact_restarts':all(r.get('restart_exact',True) for r in rows),
           'passive_heat':all(r.get('friction_heat_J',0)>=0 for r in rows)}
    (a.output/'summary.json').write_text(dumps({'rows':rows,'gates':gates,'passed':all(gates.values()),
        'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'model_sha256':hashlib.sha256(Path(model.__file__).read_bytes()).hexdigest(),
        'scope':'Fixed carrier, evolving relative rotor and two-node cable only; no powered/shared-body integration or runtime seal.'})); print(dumps({'rows':rows,'gates':gates}))
