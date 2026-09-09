"""Short cross-integrator and uncoupled-rotor checks for the bordered solver."""
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_rotating_implicit_step as model
from simulation.scripts import r13_rotating_contact_reference as reference
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite bordered solver checks')
    a.output.mkdir(parents=True); rows=[]
    for mu in (0.,.2):
        for dt in (2e-8,1e-8,5e-9):
            x=np.array([[.032,-.01,0.],[.032,.01,.001]]); v=np.zeros_like(x); mass=np.array([.01,.01]); rest=np.array([.01999])
            inertia=.002; angle=0.; omega=2.; torque=.01; heat=0.; quadrature=0.; maximum_residual=0.; saved=None; count=round(2e-7/dt)
            args=(rest,mass,inertia,2.5e6,1e9,.0325,mu,1e-8,np.zeros_like(x),torque,dt)
            initial_energy=sum(reference.contact.evaluate(x,rest,2.5e6,1e9,.0325)[1:3])+.5*inertia*omega**2
            xe=x.copy(); ve=v.copy(); ae=angle; we=omega
            for index in range(count):
                x,v,angle,omega,h,q,r,*_=model.step(x,v,angle,omega,*args); heat+=h; quadrature+=q; maximum_residual=max(maximum_residual,r)
                xe,ve,ae,we,*_=reference.step(xe,ve,ae,we,rest,mass,inertia,2.5e6,1e9,.0325,mu,np.zeros_like(x),torque,dt)
                if index+1==count//2: saved=(x.copy(),v.copy(),angle,omega,heat)
            energy=sum(reference.contact.evaluate(x,rest,2.5e6,1e9,.0325)[1:3])+.5*inertia*omega**2+.5*np.sum(mass[:,None]*v*v)
            xr,vr,ar,wr,hr=saved
            for _ in range(count-count//2): xr,vr,ar,wr,h,*_=model.step(xr,vr,ar,wr,*args); hr+=h
            row={'mu':mu,'dt':dt,'rotor_reference_difference_rad_s':abs(omega-we),'position_reference_difference_m':float(np.max(abs(x-xe))),
                 'energy_closure_J':energy+heat-torque*angle-initial_energy,'quadrature_J':quadrature,'friction_heat_J':heat,'force_residual_N_equivalent':maximum_residual,
                 'uncoupled_rotor_error':abs(omega-(2+torque/inertia*count*dt)) if mu==0 else None,
                 'restart_exact':np.array_equal(x,xr) and np.array_equal(v,vr) and angle==ar and omega==wr and heat==hr}
            rows.append(row); print(dumps(row),flush=True)
    gates={'independent_reference':all(r['position_reference_difference_m']<1e-10 and r['rotor_reference_difference_rad_s']<1e-7 for r in rows),
           'energy_identity':all(abs(r['energy_closure_J']-r['quadrature_J'])<1e-10 for r in rows),
           'uncoupled_rotor':all(r['uncoupled_rotor_error'] is None or r['uncoupled_rotor_error']<1e-12 for r in rows),
           'passive_heat':all(r['friction_heat_J']>=0 for r in rows),'restarts':all(r['restart_exact'] for r in rows)}
    (a.output/'summary.json').write_text(dumps({'rows':rows,'gates':gates,'passed':all(gates.values()),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
        'model_sha256':hashlib.sha256(Path(model.__file__).read_bytes()).hexdigest(),'friction_sha256':hashlib.sha256(Path(model.friction.__file__).read_bytes()).hexdigest(),
        'scope':'Two-node cable, fixed carrier and evolving axisymmetric rotor only. No full supported-body qualification.'}))
