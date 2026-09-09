"""Moving-center energy/momentum, gravity and Galilean covariance prerequisites."""
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_translating_carrier_step as model
from simulation.src.odm_sim.r13_reporting import dumps


def run(boost,gravity,carrier_mass):
    x=np.array([[.032,-.01,0.],[.032,.01,.001]]); v=np.tile(boost,(2,1)); center=np.zeros(3); cv=np.array(boost); angle=0.; omega=2.
    mass=np.array([.01,.01]); rest=np.array([.01999]); inertia=.002; dt=1e-8; count=20; heat=0.; qerror=0.; saved=None
    args=(rest,mass,carrier_mass,inertia,2.5e6,1e9,.0325,.2,1e-8,mass[:,None]*gravity,carrier_mass*gravity,0.,dt)
    def energy(xx,vv,cc,uu,ww):
        potential=sum(model.base.contact.evaluate(xx-cc,rest,2.5e6,1e9,.0325)[1:3])-np.sum(mass[:,None]*xx*gravity)-carrier_mass*np.dot(cc,gravity)
        return potential+.5*np.sum(mass[:,None]*vv*vv)+.5*carrier_mass*np.dot(uu,uu)+.5*inertia*ww**2
    e0=energy(x,v,center,cv,omega); p0=np.sum(mass[:,None]*v,axis=0)+carrier_mass*cv
    for index in range(count):
        x,v,center,cv,angle,omega,h,q,r=model.step(x,v,center,cv,angle,omega,*args); heat+=h; qerror+=q
        if index==9: saved=(x.copy(),v.copy(),center.copy(),cv.copy(),angle,omega,heat)
    xr,vr,cr,ur,ar,wr,hr=saved
    for _ in range(10): xr,vr,cr,ur,ar,wr,h,*_=model.step(xr,vr,cr,ur,ar,wr,*args); hr+=h
    momentum=np.sum(mass[:,None]*v,axis=0)+carrier_mass*cv
    return {'boost':boost,'gravity':gravity,'carrier_mass':carrier_mass,'positions':x,'velocity':v,'center':center,'carrier_velocity':cv,'omega':omega,
            'heat_J':heat,'quadrature_J':qerror,'energy_identity_error_J':energy(x,v,center,cv,omega)+heat-e0-qerror,
            'momentum_error':float(np.max(abs(momentum-p0-(sum(mass)+carrier_mass)*gravity*count*dt))),
            'restart_exact':np.array_equal(x,xr) and np.array_equal(v,vr) and np.array_equal(center,cr) and np.array_equal(cv,ur) and angle==ar and omega==wr and heat==hr}


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite translating-carrier checks')
    a.output.mkdir(parents=True); rows=[]
    for mass in (.2,160.):
        for boost,gravity in ((np.zeros(3),np.zeros(3)),(np.array([.1,-.2,.05]),np.zeros(3)),(np.zeros(3),np.array([0.,-9.81,0.]))):
            rows.append(run(boost,gravity,mass))
    covariance=[]
    for i in (0,3):
        base=rows[i]; moved=rows[i+1]; boost=moved['boost']; duration=2e-7
        covariance.append(float(np.max(abs(moved['positions']-base['positions']-duration*boost))))
    gates={'linear_momentum':all(r['momentum_error']<1e-10 for r in rows),'energy_identity':all(abs(r['energy_identity_error_J'])<1e-9 for r in rows),
           'restarts':all(r['restart_exact'] for r in rows),'passive_heat':all(r['heat_J']>=0 for r in rows),'Galilean_covariance':max(covariance)<1e-10}
    report={'rows':rows,'gates':gates,'passed':all(gates.values()),'Galilean_position_error_m':covariance,
            'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),'model_sha256':hashlib.sha256(Path(model.__file__).read_bytes()).hexdigest(),
            'scope':'Moving-center orientation-locked carrier and relative rotor; no articulated body or free orientation.'}
    (a.output/'summary.json').write_text(dumps(report)); print(dumps(report))
