"""Independent periodic slack-transport counterexample, not a rope replacement.

Constant prescribed material speed u, no tension or transverse force:
(partial_t + u partial_x)^2 y = 0. Smooth profiles with zero material velocity
translate exactly. The usual second-order Galerkin form can have growing
discrete modes despite the force-free continuum transport interpretation.
"""
import argparse,json
from pathlib import Path
import numpy as np
from scipy.linalg import expm


def operators(cells,speed=1.,length=1.):
    if type(cells) is not int or cells<4 or type(speed) not in (int,float) or not np.isfinite(speed) or not np.isfinite(length) or length<=0:raise ValueError('Finite periodic transport inputs')
    h=length/cells;identity=np.eye(cells);forward=np.roll(identity,-1,axis=1);backward=forward.T
    mass=h*(2*identity/3+(forward+backward)/6)
    derivative=(forward-backward)/2
    stiffness=(2*identity-forward-backward)/h
    # forward matrix above acts on y_(i-1), so orient derivative to +x.
    derivative=-derivative
    d=np.linalg.solve(mass,derivative);zero=np.zeros_like(mass)
    second=np.block([[zero,identity],[speed**2*np.linalg.solve(mass,stiffness),-2*speed*d]])
    first=np.block([[-speed*d,identity],[zero,-speed*d]])
    return mass,d,second,first


def report():
    rows=[]
    for n in (8,16,32,64):
        mass,d,second,first=operators(n);x=np.arange(n)/n;y=np.sin(2*np.pi*x);v=np.zeros(n);time=.1
        exact=np.sin(2*np.pi*(x-time));end=expm(first*time)@np.r_[y,v]
        rows.append(dict(cells=n,second_order_maximum_real_eigenvalue=float(max(np.linalg.eigvals(second).real)),material_velocity_form_maximum_real_eigenvalue=float(max(np.linalg.eigvals(first).real)),smooth_translation_max_error=float(max(abs(end[:n]-exact))),nyquist_growth_prediction=float(np.sqrt(12)*n)))
    return dict(scope=__doc__+' Periodic fixed-span oracle only; no moving outlet, spool, tension, body, contact or hardware.',rows=rows)


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--output',type=Path,required=True);a=p.parse_args()
    if a.output.exists():p.error('Fresh output')
    result=report();a.output.parent.mkdir(parents=True,exist_ok=True);a.output.write_text(json.dumps(result,indent=2));print(result)
