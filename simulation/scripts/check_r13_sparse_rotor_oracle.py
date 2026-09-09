"""Optional optimizer checks against exact single-contact references."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
ROOT=Path(__file__).resolve().parents[2]; sys.path.insert(0,str(ROOT))
from simulation.scripts import r13_sparse_rotor_oracle as oracle
from simulation.scripts.r13_proximal_rotor_step import impulse
from simulation.scripts.run_regression import manifest

if __name__=='__main__':
    p=argparse.ArgumentParser(); p.add_argument('--output',type=Path,required=True); a=p.parse_args()
    if a.output.exists(): raise SystemExit('Refusing overwrite')
    a.output.mkdir(parents=True); before=manifest(); rows=[]
    rng=np.random.default_rng(131340)
    for pinned in (False,True):
        for speed in (0.,.1,10.,-10.):
            x=np.array([[1.,0.,-.1],[1.,0.,.1]]); v=np.zeros_like(x); mass=np.array([.2,.3])
            inv=np.zeros(2) if pinned else 1/mass; inertia=.5
            n=np.array([[1.,0.,0.]]); t=np.array([.5]); N=np.array([2.])
            seed,info=oracle.solve(x,v,speed,inv,inertia,n,t,N,.2,.1)
            result=impulse(x,v,speed,mass,inv,inertia,n,t,N,.2,.1,1e-10,200,seed)
            exact_j=np.clip(speed/(.25*sum(inv)+1/inertia),-.04,.04)
            expected=speed-exact_j/inertia
            rows.append({'pinned':pinned,'speed':speed,'spin_error':abs(result[1]-expected),'heat':result[2],'residual':result[3],**info})
    gates={'exact_spin':all(r['spin_error']<1e-10 for r in rows),'passive':all(r['heat']>=-1e-14 for r in rows),'certificate':all(r['residual']<=1e-10 for r in rows)}
    report={'rows':rows,'gates':gates,'passed':all(gates.values()),'sources_unchanged':before==manifest(),'source_manifest':before}
    (a.output/'summary.json').write_text(json.dumps(report,indent=2)); print(json.dumps({'gates':gates,'passed':report['passed']}))
