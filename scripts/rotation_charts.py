"""Equivalent rotation-vector chart changes preserving physical angular rate."""
import numpy as np
from experiments.variational_winding import rotation


def rechart(q,v,starts):
    q=np.asarray(q,dtype=float).copy();v=np.asarray(v,dtype=float).copy();events=[]
    if q.shape!=v.shape or q.ndim!=1 or not np.all(np.isfinite(q)) or not np.all(np.isfinite(v)):raise ValueError('Finite complete coordinate/rate vectors')
    if len(set(starts))!=len(starts) or any(type(i) is not int or i<0 or i+3>len(q) for i in starts):raise ValueError('Distinct valid chart offsets')
    if any(abs(a-b)<3 for i,a in enumerate(starts) for b in starts[i+1:]):raise ValueError('Rotation charts must not overlap')
    for start in starts:
        old=q[start:start+3].copy();angle=np.linalg.norm(old)
        if angle<=np.pi:continue
        if angle>=2*np.pi-.05:raise ValueError('Chart singularity approached before reparameterization')
        new=old*(1-2*np.pi/angle);_,old_j=rotation(old);_,new_j=rotation(new)
        v[start:start+3]=np.linalg.solve(new_j,old_j@v[start:start+3]);q[start:start+3]=new
        events.append(dict(start=start,old_angle=float(angle),new_angle=float(np.linalg.norm(new))))
    return q,v,events
