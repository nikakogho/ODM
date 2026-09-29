"""Read-only comparison of equivalent constrained RHS/Jacobians at a saved state."""
import argparse,json
from pathlib import Path
from dataclasses import replace
from unittest.mock import patch
import numpy as np
from scipy.linalg import null_space
from scripts import n09_supported_stress as stress,physical_increment_jacobian as jac,artifact_json


def compare(path,index):
    saved=json.loads(path.read_text());f=saved['frames'][index]
    _,m,env,state,fixed,_,caps=stress.fixture(saved['kind'],saved['cells'],saved['ea_N'],saved['viscosity_N_s'])
    state=replace(state,drive=replace(state.drive,q=tuple(f['q']),v=tuple(f['v']),circuit=tuple(f['circuit']),time=f['time_s']))
    origin,rhs,_=stress.a.d.interval(m,state.drive,environment=env,fixed=fixed,isolated=True,_event_probe=True)
    zeros=np.zeros_like(origin)
    def fun(t,z):return rhs(origin+z)
    base=fun(0.,zeros);j6=jac.evaluate(fun,0.,zeros,origin);j8=jac.evaluate(fun,0.,zeros,origin,1e-8)
    def direct(matrix,free,G,bias,cells):
        Z=null_space(G);acc=bias+Z@np.linalg.solve(Z.T@matrix@Z,Z.T@matrix@(free-bias))
        return acc,np.linalg.lstsq(G.T,matrix@(acc-free),rcond=None)[0]
    with patch('scripts.n09_constraint_solve.project',direct):
        other=fun(0.,zeros);jd=jac.evaluate(fun,0.,zeros,origin)
    return dict(input=str(path),frame_index=index,time_s=f['time_s'],rhs_max_difference=float(np.max(abs(base-other))),
        jacobian_scale_max_difference=float(np.max(abs(j6-j8))),jacobian_projection_max_difference=float(np.max(abs(j6-jd))),
        jacobian_norm=float(np.linalg.norm(j6)),scale_relative_norm=float(np.linalg.norm(j6-j8)/np.linalg.norm(j6)),
        projection_relative_norm=float(np.linalg.norm(j6-jd)/np.linalg.norm(j6)),
        scope='Diagnostic at one saved physical state; not trajectory or convergence qualification')


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('input',type=Path);p.add_argument('--index',type=int,default=-1);args=p.parse_args()
    print(json.dumps(artifact_json.normalize(compare(args.input,args.index)),indent=2))
