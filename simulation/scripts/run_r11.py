"""Spatial guide, angular balance and independent torsional mode campaign."""
import hashlib
import json
import math
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT.parent))
from simulation.src.odm_sim import r11_spatial_cable as m
from simulation.src.odm_sim import r11_torsion as torsion


def network(dt):
    guides=(m.Guide(center=(-.15,0.,0.),radius=.06,stiffness=5000),m.Guide(center=(.15,.01,0.),stiffness=5000))
    model=m.Model(cells=16,gravity=(0.,0.,0.),pinned=(True,True),guides=guides)
    p=tuple((-.3+.6*i/16,.06,.01*math.sin(2*math.pi*i/16)) for i in range(17))
    v=tuple((0.,-.1*math.sin(math.pi*i/16),.05*math.sin(math.pi*i/16)) if 0<i<16 else (0.,0.,0.) for i in range(17))
    s=m.State(0,.6/1.02,p,v,impulse=(0.,0.,0.)); initial=m.evaluate(model,s); energy=angular=0.; snapshots=[]
    count=round(.01/dt)
    for tick in range(count):
        s=m.step(model,s,dt); row=m.evaluate(model,s)
        energy=max(energy,abs(row['energy']-initial['energy']+s.heat))
        angular=max(angular,float(np.linalg.norm(row['angular_momentum']-initial['angular_momentum']-s.angular_impulse)))
        if tick%max(1,count//5)==0 or tick==count-1: snapshots.append({'time':s.time,'positions':s.positions})
    return {'dt':dt,'energy_error':energy,'angular_error':angular,'heat':s.heat,'snapshots':snapshots,'guides':[vars(g) for g in guides]}


def main():
    out=ROOT/'results/r11'; out.mkdir(parents=True,exist_ok=True)
    errors=[]
    for n in (8,16,32,64):
        guide=m.Guide(friction=0,damping=0); radius=.052; angle=math.pi/2; length=radius*angle/1.03
        model=m.Model(cells=n,bending_stiffness=0,guides=(guide,),gravity=(0.,0.,0.))
        p=tuple((radius*math.cos(angle*i/n),radius*math.sin(angle*i/n),0.) for i in range(n+1))
        s=m.State(0,length,p,((0.,0.,0.),)*(n+1),impulse=(0.,0.,0.))
        force=np.sum(model.additional_terms(s)['external_force'],axis=0)
        expected=guide.stiffness*(guide.radius+model.diameter/2-radius)*radius/1.03
        errors.append(float(max(abs(force[:2]-expected))))
    spatial=[network(dt) for dt in (.00001,.000005,.0000025)]
    td=torsion.Model(viscosity=0); mass,k,_=td.operators(); root=np.sqrt(mass)
    values,vectors=np.linalg.eigh(k/root[:,None]/root[None,:]); frequency=math.sqrt(values[1]); mode=vectors[:,1]/root
    ts=torsion.State(tuple(map(float,mode*.001)),(0.,)*9); twist=[]
    for count in (20,40,80):
        s=ts
        for _ in range(count): s=torsion.step(td,s,.1/count,(0.,)*9)
        expected=np.asarray(ts.angles)*math.cos(frequency*.1)
        twist.append(float(max(abs(np.asarray(s.angles)-expected))))
    gates={'guide_quadrature_refines':all(b<a*.3 for a,b in zip(errors,errors[1:])),
           'spatial_network_energy':spatial[-1]['energy_error']<1e-5,
           'spatial_angular_balance':max(r['angular_error'] for r in spatial)<1e-7,
           'guide_friction_heats':all(r['heat']>0 for r in spatial),
           'torsion_mode_refines':all(b<a*.3 for a,b in zip(twist,twist[1:]))}
    paths=(Path(__file__),ROOT/'src/odm_sim/r10_planar_cable.py',ROOT/'src/odm_sim/r11_spatial_cable.py',ROOT/'src/odm_sim/r11_torsion.py')
    report={'checkpoint':'R11','passed':all(gates.values()),'gates':gates,'guide_errors':errors,'spatial':spatial,'torsion_errors':twist,
            'sources':{str(p.relative_to(ROOT)):hashlib.sha256(p.read_bytes()).hexdigest() for p in paths}}
    (out/'summary.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(json.dumps({'passed':report['passed'],'gates':gates,'guide_errors':errors,'torsion_errors':twist,
                      'network_energy':[r['energy_error'] for r in spatial],'angular':[r['angular_error'] for r in spatial]}))
    return 0 if report['passed'] else 1


if __name__=='__main__': raise SystemExit(main())
