"""Exact line-segment intersection with a declared oriented box proxy.

Inflating the box by a strap/tube radius is a conservative proxy, not exact
sphere-swept clearance near box corners. Touching alone is reported separately.
"""
import numpy as np


def segment_box(start,end,center,rotation,half,inflation=0.):
    a=np.asarray(start,dtype=float);b=np.asarray(end,dtype=float);c=np.asarray(center,dtype=float)
    R=np.asarray(rotation,dtype=float);h=np.asarray(half,dtype=float)
    if any(x.shape!=(3,) for x in (a,b,c,h)) or R.shape!=(3,3) or not all(np.isfinite(x).all() for x in (a,b,c,h,R)):
        raise ValueError('Finite 3D geometry required')
    if np.any(h<=0) or not np.isfinite(inflation) or inflation<0 or not np.allclose(R.T@R,np.eye(3),atol=1e-10,rtol=0) or abs(np.linalg.det(R)-1)>1e-10:
        raise ValueError('Positive box dimensions and proper rotation required')
    x=R.T@(a-c);d=R.T@(b-a);h=h+inflation;lo=0.;hi=1.
    for j in range(3):
        if abs(d[j])<1e-15:
            if abs(x[j])>h[j]:return None
        else:
            t0=(-h[j]-x[j])/d[j];t1=(h[j]-x[j])/d[j]
            lo=max(lo,min(t0,t1));hi=min(hi,max(t0,t1))
            if lo>hi:return None
    mid=x+.5*(lo+hi)*d
    return dict(enter_fraction=float(lo),exit_fraction=float(hi),length_inside_m=float((hi-lo)*np.linalg.norm(d)),
                interior=bool(hi>lo and np.all(abs(mid)<h)),touch_only=not bool(hi>lo and np.all(abs(mid)<h)))
