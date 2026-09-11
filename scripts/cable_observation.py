"""Resolved cell traction, separating elastic and viscous contributions.

Not a complete drum load-cell reaction: transported momentum and hardware
reaction must not be conflated with local constitutive cable tension.
"""
import numpy as np
from experiments import variational_winding as w


def tension(m,q,v,viscosity=0.):
    q=np.asarray(q,dtype=float);v=np.asarray(v,dtype=float);w.validate(m,q,v)
    if type(viscosity) not in (int,float) or not np.isfinite(viscosity) or viscosity<0:raise ValueError('Finite nonnegative strain viscosity')
    points=w.kinematics(m,q)[3];maps=w.kinematics(m,q)[4];h=q[6]/m.cells;rows=[]
    for i in range(m.cells):
        edge=points[i+1]-points[i];length=float(np.linalg.norm(edge));stretch=length/h
        if length<1e-14:rows.append(dict(elastic=0.,viscous=0.,total=0.,strain_rate=0.));continue
        rate_map=(edge/length)@(maps[i+1]-maps[i])/h;rate_map[6]-=stretch/q[6];rate=float(rate_map@v)
        elastic=m.ea*max(0.,stretch-1);viscous=max(-elastic,viscosity*rate) if stretch>1 else 0.
        rows.append(dict(elastic=float(elastic),viscous=float(viscous),total=float(elastic+viscous),strain_rate=rate))
    return rows
