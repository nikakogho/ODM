"""Closest points on finite straight segments for conservative capsule screens.

No anatomy, contact law, tube-end trim or manufactured joint is inferred.
The convex box-constrained quadratic is solved by its interior stationary
point and four edges, including all parallel/degenerate cases.
"""
import numpy as np


def closest(a,b,c,d):
    a,b,c,d=[np.asarray(x,dtype=float) for x in (a,b,c,d)]
    if any(x.shape!=(3,) or not np.all(np.isfinite(x)) for x in (a,b,c,d)):
        raise ValueError('Finite 3D segment endpoints required')
    u=b-a;v=d-c;w=a-c;aa=float(u@u);bb=float(u@v);cc=float(v@v)
    du=float(u@w);dv=float(v@w);candidates=[]
    def add(s,t):
        s=float(np.clip(s,0.,1.));t=float(np.clip(t,0.,1.))
        delta=w+s*u-t*v;candidates.append((float(delta@delta),s,t))
    for s in (0.,1.):add(s,(dv+s*bb)/cc if cc else 0.)
    for t in (0.,1.):add((t*bb-du)/aa if aa else 0.,t)
    determinant=aa*cc-bb*bb
    if determinant>64*np.finfo(float).eps*aa*cc:
        s=(bb*dv-cc*du)/determinant;t=(aa*dv-bb*du)/determinant
        if 0<=s<=1 and 0<=t<=1:add(s,t)
    square,s,t=min(candidates)
    return dict(distance_m=float(np.sqrt(max(0.,square))),first_fraction=s,second_fraction=t,
        first_point=(a+s*u).tolist(),second_point=(c+t*v).tolist())
