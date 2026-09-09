"""Independent finite-difference checks before using the analytical Jacobian."""
import argparse
import hashlib
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_penalty_jacobian_probe as jac
from simulation.scripts.probe_r13_implicit_penalty import forces
from simulation.src.odm_sim import r13_penalty_contact as contact
from simulation.src.odm_sim.r13_reporting import dumps


def dense(band):
    count=band.shape[1]; result=np.zeros((count,count))
    for j in range(count):
        for i in range(max(0,j-5),min(count,j+6)): result[i,j]=band[5+i-j,j]
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args(); out=a.output
    if out.exists(): raise SystemExit('Refusing to overwrite Jacobian checks')
    out.mkdir(parents=True); rng=np.random.default_rng(133); rows=[]
    for index in range(12):
        x=np.array([[.033,-.01,0.],[.031,.003,.001],[.034,.02,.004]])+rng.normal(size=(3,3))*1e-4
        rest=np.linalg.norm(np.diff(x,axis=0),axis=1)*rng.choice((.999,1.001)); delta=rng.normal(size=(3,3))*1e-8; mass=np.ones(3)
        reference_values=contact.evaluate(x,rest,2.5e6,1e9,.0325); fast_values=jac.evaluate(x,rest,2.5e6,1e9,.0325)
        force_equivalent=all(np.allclose(r,f,rtol=1e-12,atol=1e-10) for r,f in zip(reference_values,fast_values))
        h=1e-9; numeric=np.zeros((9,9))
        for j in range(9):
            plus=x.copy(); minus=x.copy(); plus.ravel()[j]+=h; minus.ravel()[j]-=h
            numeric[:,j]=(contact.evaluate(plus,rest,2.5e6,1e9,.0325)[0]-contact.evaluate(minus,rest,2.5e6,1e9,.0325)[0]).ravel()/(2*h)
        analytic=dense(jac.conservative(x,rest,2.5e6,1e9,.0325))
        conservative_error=float(np.max(abs(analytic-numeric))/max(1.,np.max(abs(numeric))))
        h=1e-12
        for j in range(9):
            plus=delta.copy(); minus=delta.copy(); plus.ravel()[j]+=h; minus.ravel()[j]-=h
            fp=forces(x,plus,rest,mass,2.5e6,1e9,.0325,.2,1e-3,1e-6)[1]
            fm=forces(x,minus,rest,mass,2.5e6,1e9,.0325,.2,1e-3,1e-6)[1]
            numeric[:,j]=(fp-fm).ravel()/(2*h)
        analytic=dense(jac.friction(x,delta,rest,1e9,.0325,.2,1e-3,1e-6))
        friction_error=float(np.max(abs(analytic-numeric))/max(1.,np.max(abs(numeric))))
        rows.append({'case':index,'force_equivalent':force_equivalent,'conservative_relative_error':conservative_error,'friction_relative_error':friction_error})
    report={'rows':rows,'passed':all(r['force_equivalent'] and r['conservative_relative_error']<1e-7 and r['friction_relative_error']<1e-6 for r in rows),
            'jacobian_sha256':hashlib.sha256(Path(jac.__file__).read_bytes()).hexdigest(),'runner_sha256':hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    (out/'summary.json').write_text(dumps(report)); print(dumps(report))
