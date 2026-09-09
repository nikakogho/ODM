"""Finite differences and exact discrete friction-work identity."""
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_rotating_implicit_forces as model
from simulation.src.odm_sim.r13_reporting import dumps


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing to overwrite rotating derivative checks')
    a.output.mkdir(parents=True); rng=np.random.default_rng(1313); rows=[]
    for index in range(16):
        old=np.array([[.032,-.005,0.],[.032,.005,.002],[.032,.015,.004]])
        delta=rng.normal(size=old.shape)*1e-6; spin=float(rng.uniform(-1e-4,1e-4)); dt=1e-4
        args=(np.array([.01,.01]),1e9,.0325,.2,1e-4,dt)
        result=model.evaluate(old,delta,spin,*args); force,torque,heat,band,col,row,corner=result
        size=old.size; analytical=np.zeros((size+1,size+1))
        for j in range(size):
            for i in range(max(0,j-5),min(size,j+6)): analytical[i,j]=band[5+i-j,j]
        analytical[:-1,-1]=col; analytical[-1,:-1]=row; analytical[-1,-1]=corner
        numerical=np.zeros_like(analytical); h=1e-10
        for j in range(size+1):
            plus=delta.copy(); minus=delta.copy(); sp=spin; sm=spin
            if j<size: plus.ravel()[j]+=h; minus.ravel()[j]-=h
            else: sp+=h; sm-=h
            fp,tp,*_=model.evaluate(old,plus,sp,*args); fm,tm,*_=model.evaluate(old,minus,sm,*args)
            numerical[:,j]=(np.r_[fp.ravel(),tp]-np.r_[fm.ravel(),tm])/(2*h)
        difference=np.max(np.abs(analytical-numerical))/max(1.,np.max(np.abs(analytical)))
        work=float(np.sum(force*delta)+torque*spin+heat)
        rows.append({'case':index,'relative_derivative_error':float(difference),'friction_work_error_J':abs(work),'heat_J':heat})
    gates={'bordered_derivatives':all(r['relative_derivative_error']<1e-5 for r in rows),
           'passive_discrete_work':all(r['friction_work_error_J']<1e-12 and r['heat_J']>=0 for r in rows)}
    report={'rows':rows,'gates':gates,'passed':all(gates.values()),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest(),
            'model_sha256':hashlib.sha256(Path(model.__file__).read_bytes()).hexdigest(),'scope':'Fixed-axis rotating virtual centerline contact only; not the full moving carrier.'}
    (a.output/'summary.json').write_text(dumps(report)); print(dumps(report))
